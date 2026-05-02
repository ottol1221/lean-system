#!/usr/bin/env python3
"""
逐行导入 dump.sql，避免 MemoryError
正确处理多行INSERT语句中的分号（如CSS样式中的;）
用法: python import_dump.py [dump.sql路径] [目标数据库路径]
"""

import sqlite3
import sys
import os


def find_statement_end(sql):
    """查找SQL语句真正的结束位置（分号不在引号内）
    返回分号的索引，如果没找到返回-1
    """
    in_quote = False
    i = 0
    length = len(sql)
    while i < length:
        ch = sql[i]
        if in_quote:
            if ch == "'":
                # SQLite转义: '' 表示一个单引号
                if i + 1 < length and sql[i + 1] == "'":
                    i += 2  # 跳过转义的引号
                    continue
                else:
                    in_quote = False
        else:
            if ch == "'":
                in_quote = True
            elif ch == ";":
                return i
        i += 1
    return -1


def import_dump(dump_path, db_path):
    if not os.path.exists(dump_path):
        print("错误: 找不到 {}".format(dump_path))
        sys.exit(1)

    if os.path.exists(db_path):
        os.remove(db_path)
        print("已删除旧数据库: {}".format(db_path))

    os.makedirs(os.path.dirname(db_path) or '.', exist_ok=True)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    line_count = 0
    statement_count = 0
    buffer = ''

    print("正在导入 {} ...".format(dump_path))

    with open(dump_path, 'r', encoding='utf-8') as f:
        for line in f:
            line_count += 1
            stripped = line.strip()

            # 跳过空行和纯注释行
            if not stripped or stripped.startswith('--'):
                continue

            # 跳过PRAGMA和事务语句（非数据语句）
            if stripped.startswith('PRAGMA') or stripped in ('BEGIN TRANSACTION;', 'COMMIT;'):
                continue

            buffer += line

            # 在buffer中查找完整的SQL语句
            while True:
                pos = find_statement_end(buffer)
                if pos < 0:
                    break

                statement = buffer[:pos].strip()
                buffer = buffer[pos + 1:]  # 跳过分号

                if not statement:
                    continue

                try:
                    cursor.execute(statement)
                    statement_count += 1
                except sqlite3.Error as e:
                    err_msg = str(e)
                    if 'already exists' not in err_msg:
                        # 截断显示避免刷屏
                        preview = statement[:80].replace('\n', ' ')
                        print("  警告 ({}): {}...".format(err_msg, preview))

                if statement_count % 1000 == 0:
                    conn.commit()
                    print("  已处理 {} 条语句...".format(statement_count))

            # 安全检查
            if len(buffer) > 10 * 1024 * 1024:
                print("  警告: 行 {} 附近buffer过大(可能缺少分号)，重置".format(line_count))
                buffer = ''

    # 处理残留
    if buffer.strip():
        pos = find_statement_end(buffer)
        if pos >= 0:
            statement = buffer[:pos].strip()
            if statement:
                try:
                    cursor.execute(statement)
                    statement_count += 1
                except sqlite3.Error:
                    pass

    conn.commit()

    # 验证导入结果
    try:
        tables = cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
        print("\n导入完成！共 {} 条语句".format(statement_count))
        print("数据库: {}".format(db_path))
        print("大小: {:.1f} MB".format(os.path.getsize(db_path) / 1024 / 1024))
        print("表:")
        for t in tables:
            try:
                count = cursor.execute("SELECT COUNT(*) FROM [{}]".format(t[0])).fetchone()[0]
                print("  {}: {} 行".format(t[0], count))
            except sqlite3.Error:
                print("  {}: (无法计数)".format(t[0]))
    except sqlite3.Error:
        print("\n导入完成！共 {} 条语句".format(statement_count))

    conn.close()


if __name__ == '__main__':
    dump_path = sys.argv[1] if len(sys.argv) > 1 else 'dump.sql'
    db_path = sys.argv[2] if len(sys.argv) > 2 else 'database/learn.db'
    import_dump(dump_path, db_path)
