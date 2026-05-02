"""
试卷相关API
"""

from fastapi import APIRouter, HTTPException, Query
from ..database import get_connection
from ..models import PaperOut, PaperListOut

router = APIRouter(tags=["papers"])


@router.get("/subjects/{subject_id}/papers", response_model=PaperListOut)
async def get_papers(
    subject_id: int,
    year: str = Query(None, description="年份筛选"),
    search: str = Query(None, description="搜索关键词"),
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=200),
):
    """获取学科下的试卷列表"""
    conn = get_connection()
    try:
        # 验证学科存在
        subj = conn.execute('SELECT * FROM subjects WHERE id = ?', (subject_id,)).fetchone()
        if not subj:
            raise HTTPException(status_code=404, detail="学科不存在")

        # 构建查询
        conditions = ['subject_id = ?']
        params = [subject_id]

        if year and year != 'all':
            conditions.append('year = ?')
            params.append(year)

        if search:
            conditions.append('name LIKE ?')
            params.append(f'%{search}%')

        where_clause = ' AND '.join(conditions)

        # 总数
        total = conn.execute(
            f'SELECT COUNT(*) FROM papers WHERE {where_clause}',
            params
        ).fetchone()[0]

        # 分页查询
        offset = (page - 1) * per_page
        rows = conn.execute(
            f'''SELECT * FROM papers WHERE {where_clause}
                ORDER BY year DESC, name DESC
                LIMIT ? OFFSET ?''',
            params + [per_page, offset]
        ).fetchall()

        items = [
            PaperOut(
                id=r['id'],
                name=r['name'],
                filename=r['filename'],
                year=r['year'],
                question_count=r['question_count'],
                has_answer_file=r['has_answer_file'],
            )
            for r in rows
        ]

        return PaperListOut(items=items, total=total, page=page, per_page=per_page)
    finally:
        conn.close()
