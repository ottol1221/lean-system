"""
答案相关API
"""

from fastapi import APIRouter, HTTPException
from ..database import get_connection
from ..models import AnswerOut
from ..config import DATA_DIR, ANSWER_DIR_NAME
from ..services.answer_parser import extract_answer_section_html

router = APIRouter(tags=["answers"])


@router.get("/questions/{question_id}/answer", response_model=AnswerOut)
async def get_answer(question_id: int):
    """获取题目的答案详情"""
    conn = get_connection()
    try:
        # 查询题目信息
        row = conn.execute(
            '''SELECT q.*, p.filename, p.has_answer_file
               FROM questions q
               JOIN papers p ON q.paper_id = p.id
               WHERE q.id = ?''',
            (question_id,)
        ).fetchone()

        if not row:
            raise HTTPException(status_code=404, detail="题目不存在")

        answer_html = row['answer_html']
        answer_text = row['answer_text']

        # 如果没有缓存的答案HTML，尝试从文件提取
        if not answer_html and row['has_answer_file']:
            answer_file = DATA_DIR / ANSWER_DIR_NAME / row['filename']
            if answer_file.exists():
                answer_html = extract_answer_section_html(
                    answer_file, row['question_num'], ANSWER_DIR_NAME
                )
                # 缓存到数据库
                if answer_html:
                    conn.execute(
                        'UPDATE questions SET answer_html = ? WHERE id = ?',
                        (answer_html, question_id)
                    )
                    conn.commit()

        answer_url = f'/data/{ANSWER_DIR_NAME}/{row["filename"]}#q{row["question_num"]}' if row['filename'] else None

        return AnswerOut(
            answer_text=answer_text,
            answer_html=answer_html,
            answer_url=answer_url,
        )
    finally:
        conn.close()


@router.get("/sections/{section_id}/answer", response_model=AnswerOut)
async def get_section_answer(section_id: int):
    """获取英语大题的答案详情"""
    conn = get_connection()
    try:
        row = conn.execute(
            '''SELECT es.*, p.filename, p.has_answer_file
               FROM english_sections es
               JOIN papers p ON es.paper_id = p.id
               WHERE es.id = ?''',
            (section_id,)
        ).fetchone()

        if not row:
            raise HTTPException(status_code=404, detail="大题不存在")

        answer_html = row['answer_html']
        answer_url = f'/data/{ANSWER_DIR_NAME}/{row["filename"]}#sec{row["section_index"]}' if row['filename'] else None

        return AnswerOut(
            answer_text=None,
            answer_html=answer_html,
            answer_url=answer_url,
        )
    finally:
        conn.close()
