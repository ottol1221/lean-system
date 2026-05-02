import sqlite3
from pathlib import Path
from .config import DB_PATH, DB_DIR


def get_connection():
    """获取数据库连接"""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    """初始化数据库表结构"""
    DB_DIR.mkdir(parents=True, exist_ok=True)
    conn = get_connection()
    try:
        conn.executescript('''
            CREATE TABLE IF NOT EXISTS subjects (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                name            TEXT NOT NULL UNIQUE,
                folder          TEXT NOT NULL UNIQUE,
                color           TEXT,
                icon            TEXT,
                gradient        TEXT,
                is_english      INTEGER DEFAULT 0,
                skip_questions  INTEGER DEFAULT 0,
                created_at      TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS papers (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                subject_id      INTEGER NOT NULL REFERENCES subjects(id),
                name            TEXT NOT NULL,
                filename        TEXT NOT NULL,
                year            TEXT NOT NULL,
                question_count  INTEGER DEFAULT 0,
                has_answer_file INTEGER DEFAULT 0,
                created_at      TEXT DEFAULT (datetime('now')),
                UNIQUE(subject_id, filename)
            );

            CREATE TABLE IF NOT EXISTS questions (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                paper_id        INTEGER NOT NULL REFERENCES papers(id),
                subject_id      INTEGER NOT NULL REFERENCES subjects(id),
                question_num    INTEGER NOT NULL,
                text_content    TEXT,
                html_content    TEXT,
                answer_text     TEXT,
                answer_html     TEXT,
                knowledge_point TEXT,
                type_code       TEXT,
                type_description TEXT,
                explanation     TEXT,
                options_text    TEXT,
                embedding       BLOB,
                created_at      TEXT DEFAULT (datetime('now')),
                UNIQUE(paper_id, question_num)
            );

            CREATE TABLE IF NOT EXISTS english_sections (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                paper_id        INTEGER NOT NULL REFERENCES papers(id),
                subject_id      INTEGER NOT NULL REFERENCES subjects(id),
                section_type    TEXT NOT NULL,
                section_name    TEXT NOT NULL,
                section_index   INTEGER NOT NULL,
                text_content    TEXT,
                html_content    TEXT,
                answer_html     TEXT,
                created_at      TEXT DEFAULT (datetime('now')),
                UNIQUE(paper_id, section_index)
            );

            CREATE INDEX IF NOT EXISTS idx_papers_subject ON papers(subject_id);
            CREATE INDEX IF NOT EXISTS idx_papers_year ON papers(year);
            CREATE INDEX IF NOT EXISTS idx_questions_paper ON questions(paper_id);
            CREATE INDEX IF NOT EXISTS idx_questions_num ON questions(question_num);
            CREATE INDEX IF NOT EXISTS idx_questions_subject ON questions(subject_id);
            CREATE INDEX IF NOT EXISTS idx_english_sections_paper ON english_sections(paper_id);
            CREATE INDEX IF NOT EXISTS idx_english_sections_type ON english_sections(section_type);
            CREATE INDEX IF NOT EXISTS idx_english_sections_subject ON english_sections(subject_id);

            CREATE TABLE IF NOT EXISTS ai_questions (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                subject_id      INTEGER NOT NULL REFERENCES subjects(id),
                question_num    INTEGER,
                html_content    TEXT,
                answer_text     TEXT,
                answer_html     TEXT,
                difficulty      TEXT,
                topic           TEXT,
                source          TEXT,
                created_at      TEXT DEFAULT (datetime('now'))
            );

            CREATE INDEX IF NOT EXISTS idx_ai_questions_subject ON ai_questions(subject_id);
        ''')

        conn.commit()
    finally:
        conn.close()


def reset_db():
    """重置数据库（删除所有数据并重新建表）"""
    if DB_PATH.exists():
        DB_PATH.unlink()
    init_db()
