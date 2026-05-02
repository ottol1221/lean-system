#!/usr/bin/env python3
"""
数据迁移CLI
用法:
  python backend/migrate.py [--reset] [--embeddings]
"""

import sys
import os
import asyncio
from pathlib import Path

# 添加backend到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 加载 .env 文件
from dotenv import load_dotenv
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(env_path)

from app.database import init_db, reset_db, get_connection
from app.services.answer_parser import add_anchors_to_answer_files, add_section_anchors_to_english_answers
from app.services.import_service import import_all
from app.config import DATA_DIR, ANSWER_DIR_NAME


async def generate_embeddings():
    """为所有题目生成嵌入向量"""
    from app.services.embedding import get_embedding_provider
    import json

    try:
        provider = get_embedding_provider()
    except ValueError as e:
        print(f"  跳过: {e}")
        return

    conn = get_connection()
    try:
        # 获取没有嵌入的题目
        rows = conn.execute(
            "SELECT id, text_content FROM questions WHERE embedding IS NULL AND text_content IS NOT NULL"
        ).fetchall()

        if not rows:
            print("  所有题目已有嵌入向量")
            return

        print(f"  需要生成嵌入的题目: {len(rows)}")

        # 批量处理
        batch_size = 50
        for i in range(0, len(rows), batch_size):
            batch = rows[i:i + batch_size]
            texts = [r['text_content'][:500] for r in batch]  # 截断避免过长
            ids = [r['id'] for r in batch]

            try:
                embeddings = await provider.embed(texts)
                for id_, emb in zip(ids, embeddings):
                    emb_blob = json.dumps(emb).encode('utf-8')
                    conn.execute(
                        "UPDATE questions SET embedding = ? WHERE id = ?",
                        (emb_blob, id_)
                    )
                conn.commit()
                print(f"  已处理 {min(i + batch_size, len(rows))}/{len(rows)}")
            except Exception as e:
                print(f"  批次 {i//batch_size + 1} 失败: {e}")

        print("  嵌入向量生成完成")
    finally:
        conn.close()


def main():
    reset = '--reset' in sys.argv
    do_embeddings = '--embeddings' in sys.argv

    print("=" * 50)
    print("广东省广州市中考模拟卷 - 数据迁移工具")
    print("=" * 50)

    if reset:
        print("重置数据库...")
        reset_db()
    else:
        print("初始化数据库...")
        init_db()

    print("\n处理答案文件锚点...")
    anchor_count = add_anchors_to_answer_files(DATA_DIR, ANSWER_DIR_NAME)
    print(f"  已处理 {anchor_count} 个答案文件")

    print("处理英语答案大题锚点...")
    english_anchor_count = add_section_anchors_to_english_answers(DATA_DIR, ANSWER_DIR_NAME)
    print(f"  已处理 {english_anchor_count} 个英语答案文件")

    print("\n导入数据...")
    total_papers, total_questions = import_all()

    if do_embeddings:
        print("\n生成嵌入向量...")
        asyncio.run(generate_embeddings())

    print("=" * 50)
    print("迁移完成！")
    print(f"数据库位置: {os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'database', 'learn.db')}")


if __name__ == '__main__':
    main()
