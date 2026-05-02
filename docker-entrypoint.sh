#!/bin/bash
set -e

DB_PATH="${DB_PATH:-/app/database/learn.db}"
DUMP_PATH="${DUMP_PATH:-/app/dump.sql}"

# 首次启动：数据库不存在时自动导入
if [ ! -f "$DB_PATH" ] && [ -f "$DUMP_PATH" ]; then
    echo "=== 数据库不存在，正在从 $DUMP_PATH 导入 ==="
    python import_dump.py "$DUMP_PATH" "$DB_PATH"
    echo "=== 导入完成 ==="
fi

mkdir -p "$(dirname "$DB_PATH")"

exec "$@"
