"""AI出题相关API"""

import json
from typing import List, Dict, Any
from fastapi import APIRouter, HTTPException, Query
from ..database import get_connection
from ..models import AIGenerateRequest, AIQuestionOut, AIQuestionListOut
from ..services.ai_generator import get_provider
from ..services.embedding import get_embedding_provider, find_most_similar
from ..config import AI_PROVIDER

router = APIRouter(tags=["ai-questions"])


async def find_relevant_examples(
    conn,
    subject_id: int,
    topic: str,
    limit: int = 3,
) -> List[Dict[str, Any]]:
    """使用嵌入向量查找与主题相关的题目"""
    if not topic:
        # 没有主题，随机选择
        rows = conn.execute(
            """SELECT html_content, answer_text
               FROM questions
               WHERE subject_id = ? AND answer_text IN ('A','B','C','D')
               ORDER BY RANDOM() LIMIT ?""",
            (subject_id, limit)
        ).fetchall()
        return [dict(r) for r in rows]

    # 检查是否有嵌入向量
    has_embeddings = conn.execute(
        "SELECT COUNT(*) as cnt FROM questions WHERE subject_id = ? AND embedding IS NOT NULL",
        (subject_id,)
    ).fetchone()['cnt']

    if has_embeddings == 0:
        # 没有嵌入向量，回退到FTS搜索
        rows = conn.execute(
            """SELECT html_content, answer_text
               FROM questions
               WHERE subject_id = ? AND answer_text IN ('A','B','C','D') AND text_content LIKE ?
               ORDER BY RANDOM() LIMIT ?""",
            (subject_id, f'%{topic}%', limit)
        ).fetchall()
        if not rows:
            # FTS也没结果，随机选
            rows = conn.execute(
                """SELECT html_content, answer_text
                   FROM questions
                   WHERE subject_id = ? AND answer_text IN ('A','B','C','D')
                   ORDER BY RANDOM() LIMIT ?""",
                (subject_id, limit)
            ).fetchall()
        return [dict(r) for r in rows]

    # 使用嵌入向量查找相关题目
    try:
        embedding_provider = get_embedding_provider()
    except ValueError:
        # 嵌入服务不可用，回退到随机
        rows = conn.execute(
            """SELECT html_content, answer_text
               FROM questions
               WHERE subject_id = ? AND answer_text IN ('A','B','C','D')
               ORDER BY RANDOM() LIMIT ?""",
            (subject_id, limit)
        ).fetchall()
        return [dict(r) for r in rows]

    # 生成主题的嵌入向量
    try:
        topic_embeddings = await embedding_provider.embed([topic])
        topic_embedding = topic_embeddings[0]
    except Exception:
        rows = conn.execute(
            """SELECT html_content, answer_text
               FROM questions
               WHERE subject_id = ? AND answer_text IN ('A','B','C','D')
               ORDER BY RANDOM() LIMIT ?""",
            (subject_id, limit)
        ).fetchall()
        return [dict(r) for r in rows]

    # 获取所有有嵌入的题目
    rows = conn.execute(
        """SELECT id, embedding
           FROM questions
           WHERE subject_id = ? AND embedding IS NOT NULL AND answer_text IN ('A','B','C','D')""",
        (subject_id,)
    ).fetchall()

    # 解析嵌入向量
    candidates = []
    for row in rows:
        try:
            emb = json.loads(row['embedding'])
            candidates.append((row['id'], emb))
        except (json.JSONDecodeError, KeyError):
            continue

    if not candidates:
        rows = conn.execute(
            """SELECT html_content, answer_text
               FROM questions
               WHERE subject_id = ? AND answer_text IN ('A','B','C','D')
               ORDER BY RANDOM() LIMIT ?""",
            (subject_id, limit)
        ).fetchall()
        return [dict(r) for r in rows]

    # 找最相似的题目
    similar_ids = find_most_similar(topic_embedding, candidates, top_k=limit)

    if not similar_ids:
        rows = conn.execute(
            """SELECT html_content, answer_text
               FROM questions
               WHERE subject_id = ? AND answer_text IN ('A','B','C','D')
               ORDER BY RANDOM() LIMIT ?""",
            (subject_id, limit)
        ).fetchall()
        return [dict(r) for r in rows]

    # 获取题目详情
    placeholders = ','.join(['?'] * len(similar_ids))
    rows = conn.execute(
        f"""SELECT html_content, answer_text
            FROM questions
            WHERE id IN ({placeholders})""",
        similar_ids
    ).fetchall()

    return [dict(r) for r in rows]


@router.post("/subjects/{subject_id}/questions/generate", response_model=AIQuestionListOut)
async def generate_questions(subject_id: int, req: AIGenerateRequest):
    """AI生成题目"""
    conn = get_connection()
    try:
        # 验证学科存在
        subject = conn.execute(
            "SELECT name FROM subjects WHERE id = ?", (subject_id,)
        ).fetchone()
        if not subject:
            raise HTTPException(status_code=404, detail="学科不存在")

        subject_name = subject['name']

        # 获取示例题目（语义搜索或随机）
        examples = []
        if req.use_existing_as_example:
            examples = await find_relevant_examples(conn, subject_id, req.topic)

        # 获取AI provider并生成
        try:
            provider = get_provider()
        except ValueError as e:
            raise HTTPException(status_code=500, detail=str(e))

        prompt = provider._build_prompt(
            subject_name=subject_name,
            count=req.count,
            difficulty=req.difficulty,
            topic=req.topic,
            examples=examples,
        )

        try:
            questions = await provider.generate(prompt, req.count)
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"AI API调用失败: {str(e)}")

        # 保存到数据库
        source = f'ai_{AI_PROVIDER}'
        saved_questions = []
        for i, q in enumerate(questions, 1):
            cursor = conn.execute(
                """INSERT INTO ai_questions
                   (subject_id, question_num, html_content, answer_text, answer_html, difficulty, topic, source)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (subject_id, i, q.html_content, q.answer_text, q.answer_html, req.difficulty, req.topic, source)
            )
            saved_questions.append(AIQuestionOut(
                id=cursor.lastrowid,
                question_num=i,
                html_content=q.html_content,
                answer_text=q.answer_text,
                answer_html=q.answer_html,
                difficulty=req.difficulty,
                topic=req.topic,
                source=source,
            ))

        conn.commit()
        return AIQuestionListOut(items=saved_questions, total=len(saved_questions))

    finally:
        conn.close()


@router.get("/subjects/{subject_id}/ai-questions", response_model=AIQuestionListOut)
async def list_ai_questions(
    subject_id: int,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
):
    """获取AI生成的题目列表"""
    conn = get_connection()
    try:
        # 验证学科存在
        subject = conn.execute(
            "SELECT id FROM subjects WHERE id = ?", (subject_id,)
        ).fetchone()
        if not subject:
            raise HTTPException(status_code=404, detail="学科不存在")

        offset = (page - 1) * per_page

        total = conn.execute(
            "SELECT COUNT(*) as cnt FROM ai_questions WHERE subject_id = ?",
            (subject_id,)
        ).fetchone()['cnt']

        rows = conn.execute(
            """SELECT id, question_num, html_content, answer_text, answer_html,
                      difficulty, topic, source, created_at
               FROM ai_questions
               WHERE subject_id = ?
               ORDER BY created_at DESC
               LIMIT ? OFFSET ?""",
            (subject_id, per_page, offset)
        ).fetchall()

        items = [AIQuestionOut(**dict(r)) for r in rows]
        return AIQuestionListOut(items=items, total=total)

    finally:
        conn.close()


@router.delete("/ai-questions/{question_id}")
async def delete_ai_question(question_id: int):
    """删除AI生成的题目"""
    conn = get_connection()
    try:
        result = conn.execute(
            "DELETE FROM ai_questions WHERE id = ?", (question_id,)
        )
        conn.commit()
        if result.rowcount == 0:
            raise HTTPException(status_code=404, detail="题目不存在")
        return {"message": "已删除"}
    finally:
        conn.close()


@router.delete("/subjects/{subject_id}/ai-questions")
async def clear_ai_questions(subject_id: int):
    """清空学科的所有AI题目"""
    conn = get_connection()
    try:
        conn.execute(
            "DELETE FROM ai_questions WHERE subject_id = ?", (subject_id,)
        )
        conn.commit()
        return {"message": "已清空"}
    finally:
        conn.close()
