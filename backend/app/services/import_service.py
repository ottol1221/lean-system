"""
数据迁移服务
从HTML试卷文件导入数据到SQLite数据库
"""

import sqlite3
from pathlib import Path
from ..config import DATA_DIR, ANSWER_DIR_NAME, SUBJECTS
from ..database import get_connection
from .paper_parser import read_html_file, extract_year, extract_questions, extract_english_questions
from .answer_parser import (
    add_anchors_to_answer_files,
    add_section_anchors_to_english_answers,
    extract_answers_from_file,
    extract_answer_section_html,
)


def import_subjects(conn):
    """导入学科配置"""
    for subj in SUBJECTS:
        conn.execute(
            '''INSERT OR IGNORE INTO subjects (name, folder, color, icon, gradient, is_english, skip_questions)
               VALUES (?, ?, ?, ?, ?, ?, ?)''',
            (subj['name'], subj['folder'], subj.get('color'), subj.get('icon'),
             subj.get('gradient'), 1 if subj.get('is_english') else 0,
             1 if subj.get('skip_questions') else 0)
        )
    conn.commit()


def import_papers(conn, subject_id, folder, is_english=False, skip_questions=False):
    """导入一个学科的所有试卷"""
    folder_path = DATA_DIR / folder
    answer_dir = DATA_DIR / ANSWER_DIR_NAME

    if not folder_path.exists():
        print(f"  文件夹不存在: {folder_path}")
        return 0, 0

    paper_count = 0
    question_count = 0

    for f in sorted(folder_path.iterdir()):
        if not f.is_file() or f.suffix.lower() != '.html':
            continue
        if f.name.lower() == 'index.html':
            continue

        filename = f.name
        name = f.stem
        year = extract_year(filename)

        # 解析题目
        questions = []
        if is_english:
            try:
                content, _ = read_html_file(f)
                questions = extract_english_questions(content, filename, subject_folder=folder)
            except Exception as e:
                print(f"  警告: 无法解析 {filename}: {e}")
        elif not skip_questions:
            try:
                content, _ = read_html_file(f)
                questions = extract_questions(content, filename, subject_folder=folder)
            except Exception as e:
                print(f"  警告: 无法解析 {filename}: {e}")

        # 检查答案文件是否存在
        answer_file = answer_dir / filename
        has_answer = 1 if answer_file.exists() else 0

        # 提取答案文本
        answers_data = {}
        if has_answer and not is_english and not skip_questions:
            try:
                answers_data = extract_answers_from_file(answer_file, filename, ANSWER_DIR_NAME)
            except Exception as e:
                pass

        # 插入试卷记录
        cursor = conn.execute(
            '''INSERT OR IGNORE INTO papers (subject_id, name, filename, year, question_count, has_answer_file)
               VALUES (?, ?, ?, ?, ?, ?)''',
            (subject_id, name, filename, year, len(questions), has_answer)
        )

        if cursor.rowcount == 0:
            # 已存在，获取paper_id
            row = conn.execute(
                'SELECT id FROM papers WHERE subject_id = ? AND filename = ?',
                (subject_id, filename)
            ).fetchone()
            paper_id = row['id']
        else:
            paper_id = cursor.lastrowid

        # 插入题目/英语大题
        if is_english:
            for sec in questions:
                conn.execute(
                    '''INSERT OR IGNORE INTO english_sections
                       (paper_id, subject_id, section_type, section_name, section_index, text_content, html_content)
                       VALUES (?, ?, ?, ?, ?, ?, ?)''',
                    (paper_id, subject_id, sec['type'], sec['name'], sec['secIdx'],
                     sec.get('text'), sec.get('html'))
                )
                question_count += 1
        elif not skip_questions:
            for q in questions:
                answer_text = answers_data.get(q['num'], '')
                conn.execute(
                    '''INSERT OR IGNORE INTO questions
                       (paper_id, subject_id, question_num, text_content, html_content, answer_text)
                       VALUES (?, ?, ?, ?, ?, ?)''',
                    (paper_id, subject_id, q['num'], q.get('text'), q.get('html'), answer_text)
                )
                question_count += 1

        paper_count += 1

    conn.commit()
    return paper_count, question_count


def cache_answer_html(conn):
    """缓存答案HTML片段到数据库"""
    answer_dir = DATA_DIR / ANSWER_DIR_NAME
    if not answer_dir.exists():
        return

    # 缓存标准学科的答案HTML
    rows = conn.execute(
        '''SELECT q.id, q.question_num, p.filename
           FROM questions q JOIN papers p ON q.paper_id = p.id
           WHERE q.answer_html IS NULL AND p.has_answer_file = 1'''
    ).fetchall()

    cached = 0
    for row in rows:
        answer_file = answer_dir / row['filename']
        if not answer_file.exists():
            continue
        html = extract_answer_section_html(answer_file, row['question_num'], ANSWER_DIR_NAME)
        if html:
            conn.execute('UPDATE questions SET answer_html = ? WHERE id = ?', (html, row['id']))
            cached += 1

    conn.commit()
    if cached > 0:
        print(f"  缓存了 {cached} 个答案HTML片段")

    # 缓存英语大题的答案HTML
    rows = conn.execute(
        '''SELECT es.id, es.section_index, p.filename
           FROM english_sections es JOIN papers p ON es.paper_id = p.id
           WHERE es.answer_html IS NULL AND p.has_answer_file = 1'''
    ).fetchall()

    cached = 0
    for row in rows:
        answer_file = answer_dir / row['filename']
        if not answer_file.exists():
            continue
        try:
            content, _ = read_html_file(answer_file)
            # 查找section锚点
            import re
            pattern = re.compile(rf'<a\s+id=["\']?sec{row["section_index"]}["\']?\s*>\s*</a>')
            match = pattern.search(content)
            if match:
                start = match.end()
                # 查找下一个section锚点
                next_pattern = re.compile(r'<a\s+id=["\']?sec\d+["\']?\s*>\s*</a>')
                next_match = next_pattern.search(content, start)
                if next_match:
                    section_html = content[start:next_match.start()]
                else:
                    section_html = content[start:start + 5000]

                # 重写图片路径
                answer_files_dir = Path(row['filename']).stem + '.files'
                def fix_img(m):
                    src = m.group(1)
                    if not src.startswith(('http://', 'https://', '../', '/')):
                        return m.group(0).replace(src, f'/data/{ANSWER_DIR_NAME}/{answer_files_dir}/{Path(src).name}')
                    return m.group(0)
                section_html = re.sub(r'<img[^>]*src=["\']([^"\']+)["\'][^>]*>', fix_img, section_html, flags=re.IGNORECASE)

                conn.execute('UPDATE english_sections SET answer_html = ? WHERE id = ?', (section_html.strip(), row['id']))
                cached += 1
        except Exception:
            pass

    conn.commit()
    if cached > 0:
        print(f"  缓存了 {cached} 个英语答案HTML片段")


def rebuild_fts(conn):
    """重建FTS索引（已禁用，使用LIKE搜索）"""
    pass


def import_all():
    """执行完整的数据导入"""
    conn = get_connection()
    try:
        # 导入学科
        print("导入学科配置...")
        import_subjects(conn)

        # 获取学科列表
        subjects = conn.execute('SELECT * FROM subjects ORDER BY id').fetchall()

        total_papers = 0
        total_questions = 0

        for subj in subjects:
            is_english = bool(subj['is_english'])
            skip = bool(subj['skip_questions'])

            print(f"处理 {subj['name']}...")
            paper_count, question_count = import_papers(
                conn, subj['id'], subj['folder'],
                is_english=is_english, skip_questions=skip
            )

            if is_english:
                print(f"  {subj['name']}: {paper_count} 份试卷, {question_count} 个大题分类")
            elif skip:
                print(f"  {subj['name']}: {paper_count} 份试卷 (跳过题目提取)")
            else:
                print(f"  {subj['name']}: {paper_count} 份试卷, {question_count} 道题目")

            total_papers += paper_count
            total_questions += question_count

        # 缓存答案HTML
        print("缓存答案HTML...")
        cache_answer_html(conn)

        # 重建FTS索引
        print("重建FTS索引...")
        rebuild_fts(conn)

        print(f"\n总计: {total_papers} 份试卷, {total_questions} 个条目")
        return total_papers, total_questions

    finally:
        conn.close()
