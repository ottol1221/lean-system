"""
统计API
"""

from fastapi import APIRouter
from ..database import get_connection
from ..models import StatsOut

router = APIRouter(tags=["stats"])


@router.get("/stats", response_model=StatsOut)
async def get_stats():
    """获取首页统计信息"""
    conn = get_connection()
    try:
        total_papers = conn.execute('SELECT COUNT(*) FROM papers').fetchone()[0]
        total_questions = conn.execute('SELECT COUNT(*) FROM questions').fetchone()[0]
        total_sections = conn.execute('SELECT COUNT(*) FROM english_sections').fetchone()[0]

        subjects = []
        rows = conn.execute('SELECT * FROM subjects ORDER BY id').fetchall()
        for subj in rows:
            paper_count = conn.execute(
                'SELECT COUNT(*) FROM papers WHERE subject_id = ?',
                (subj['id'],)
            ).fetchone()[0]

            if subj['is_english']:
                question_count = conn.execute(
                    'SELECT COUNT(*) FROM english_sections WHERE subject_id = ?',
                    (subj['id'],)
                ).fetchone()[0]
            elif subj['skip_questions']:
                question_count = 0
            else:
                question_count = conn.execute(
                    'SELECT COUNT(*) FROM questions WHERE subject_id = ?',
                    (subj['id'],)
                ).fetchone()[0]

            subjects.append({
                'name': subj['name'],
                'folder': subj['folder'],
                'paper_count': paper_count,
                'question_count': question_count,
            })

        return StatsOut(
            total_papers=total_papers,
            total_questions=total_questions + total_sections,
            subjects=subjects,
        )
    finally:
        conn.close()
