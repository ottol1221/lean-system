"""
英语大题分类API
"""

from fastapi import APIRouter, HTTPException, Query
from ..database import get_connection
from ..models import SectionOut
from ..config import ANSWER_DIR_NAME

router = APIRouter(tags=["sections"])


@router.get("/subjects/{subject_id}/sections", response_model=list[SectionOut])
async def get_sections(
    subject_id: int,
    type: str = Query(None, description="题型筛选"),
):
    """获取英语大题分类列表"""
    conn = get_connection()
    try:
        subj = conn.execute('SELECT * FROM subjects WHERE id = ?', (subject_id,)).fetchone()
        if not subj:
            raise HTTPException(status_code=404, detail="学科不存在")

        conditions = ['es.subject_id = ?']
        params = [subject_id]

        if type:
            conditions.append('es.section_type = ?')
            params.append(type)

        where_clause = ' AND '.join(conditions)

        rows = conn.execute(
            f'''SELECT es.*, p.name as paper_name, p.filename as paper_filename
                FROM english_sections es
                JOIN papers p ON es.paper_id = p.id
                WHERE {where_clause}
                ORDER BY p.year DESC, es.section_index''',
            params
        ).fetchall()

        result = []
        for r in rows:
            answer_url = f'/data/{ANSWER_DIR_NAME}/{r["paper_filename"]}#sec{r["section_index"]}' if r['paper_filename'] else None
            result.append(SectionOut(
                id=r['id'],
                section_type=r['section_type'],
                section_name=r['section_name'],
                section_index=r['section_index'],
                text_content=r['text_content'],
                html_content=r['html_content'],
                paper_name=r['paper_name'],
                paper_filename=r['paper_filename'],
                answer_url=answer_url,
            ))

        return result
    finally:
        conn.close()
