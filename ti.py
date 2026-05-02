import sqlite3
conn = sqlite3.connect('database/learn.db')
with open('dump.sql', 'w', encoding='utf-8') as f:
    for line in conn.iterdump():
        if 'fts' not in line.lower():
            f.write(line + '\n')
conn.close()
print('导出完成')