"""
题目相关API
"""

import re
import random
from fastapi import APIRouter, HTTPException, Query
from ..database import get_connection
from ..models import QuestionOut, QuestionListOut, QuizQuestionOut
from ..config import ANSWER_DIR_NAME

router = APIRouter(tags=["questions"])


@router.get("/subjects/{subject_id}/questions/search", response_model=QuestionListOut)
async def search_questions(
    subject_id: int,
    num: int = Query(None, description="题号"),
    keyword: str = Query(None, description="关键词"),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
):
    """搜索题目"""
    conn = get_connection()
    try:
        subj = conn.execute('SELECT * FROM subjects WHERE id = ?', (subject_id,)).fetchone()
        if not subj:
            raise HTTPException(status_code=404, detail="学科不存在")

        conditions = ['q.subject_id = ?']
        params = [subject_id]

        if num is not None:
            conditions.append('q.question_num = ?')
            params.append(num)

        if keyword:
            # 使用LIKE搜索（兼容旧版SQLite）
            conditions.append('q.text_content LIKE ?')
            params.append(f'%{keyword}%')

        where_clause = ' AND '.join(conditions)

        total = conn.execute(
            f'SELECT COUNT(*) FROM questions q WHERE {where_clause}',
            params
        ).fetchone()[0]

        offset = (page - 1) * per_page
        rows = conn.execute(
            f'''SELECT q.*, p.name as paper_name, p.filename as paper_filename
                FROM questions q
                JOIN papers p ON q.paper_id = p.id
                WHERE {where_clause}
                ORDER BY p.year DESC, q.question_num
                LIMIT ? OFFSET ?''',
            params + [per_page, offset]
        ).fetchall()

        items = []
        for r in rows:
            answer_url = f'/data/{ANSWER_DIR_NAME}/{r["paper_filename"]}#q{r["question_num"]}' if r['paper_filename'] else None
            items.append(QuestionOut(
                id=r['id'],
                question_num=r['question_num'],
                text_content=r['text_content'],
                html_content=r['html_content'],
                answer_text=r['answer_text'],
                paper_name=r['paper_name'],
                paper_filename=r['paper_filename'],
                answer_url=answer_url,
            ))

        return QuestionListOut(items=items, total=total, page=page, per_page=per_page)
    finally:
        conn.close()


@router.get("/subjects/{subject_id}/questions/quiz", response_model=list[QuizQuestionOut])
async def get_quiz_questions(
    subject_id: int,
    count: int = Query(10, ge=1, le=50),
    min_num: int = Query(1, ge=1),
    max_num: int = Query(50, ge=1, le=50),
):
    """获取随机选择题（刷题模式）"""
    conn = get_connection()
    try:
        subj = conn.execute('SELECT * FROM subjects WHERE id = ?', (subject_id,)).fetchone()
        if not subj:
            raise HTTPException(status_code=404, detail="学科不存在")

        # 获取范围内有答案的选择题（答案为A/B/C/D）
        rows = conn.execute(
            '''SELECT q.*, p.filename as paper_filename
               FROM questions q
               JOIN papers p ON q.paper_id = p.id
               WHERE q.subject_id = ? AND q.question_num BETWEEN ? AND ?
               AND q.answer_text IS NOT NULL AND q.answer_text != ''
               AND UPPER(TRIM(q.answer_text)) IN ('A', 'B', 'C', 'D')
               AND q.html_content IS NOT NULL''',
            (subject_id, min_num, max_num)
        ).fetchall()

        if not rows:
            return []

        # 随机选择
        selected = random.sample(rows, min(count, len(rows)))

        result = []
        for r in selected:
            # 提取选项
            options = extract_options(r['html_content'] or '')
            result.append(QuizQuestionOut(
                id=r['id'],
                question_num=r['question_num'],
                html_content=r['html_content'],
                answer_text=r['answer_text'],
                options=options,
                paper_filename=r['paper_filename'],
            ))

        return result
    finally:
        conn.close()


def extract_options(html_content):
    """从HTML中提取A/B/C/D选项"""
    if not html_content:
        return []

    options = []
    # 使用更宽松的模式匹配选项
    # 先找到所有 A. B. C. D. 的位置
    positions = list(re.finditer(r'(?<![a-zA-Z])([A-D])\s*[\.．、]', html_content))

    for i, match in enumerate(positions):
        letter = match.group(1).upper()
        start = match.end()
        # 结束位置是下一个选项或文本结束
        if i + 1 < len(positions):
            end = positions[i + 1].start()
        else:
            end = len(html_content)

        content = html_content[start:end]
        # 清理HTML，保留图片信息
        display = re.sub(r'<img[^>]*>', '[图片]', content)
        display = re.sub(r'<[^>]+>', ' ', display)
        display = re.sub(r'&nbsp;', ' ', display)
        display = re.sub(r'\s+', ' ', display).strip()
        # 去掉开头的换行和空格
        display = display.strip('\r\n\t ')

        # 提取图片src用于前端显示
        img_match = re.search(r'<img[^>]*src=["\']([^"\']+)["\']', content)
        img_src = img_match.group(1) if img_match else None

        if display and len(display) < 500:
            options.append({
                'letter': letter,
                'content': display,
                'img_src': img_src,
            })

    return options
