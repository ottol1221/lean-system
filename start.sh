#!/bin/bash
# CentOS 7 启动脚本
# 用法: ./start.sh [start|stop|restart|status]
# 生产模式（前端由FastAPI服务）: 只启动后端即可

# 配置
PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKEND_PORT=8080
BACKEND_PID_FILE="$PROJECT_DIR/pids/backend.pid"
LOG_DIR="$PROJECT_DIR/logs"

# 创建日志和PID目录
mkdir -p "$LOG_DIR"
mkdir -p "$PROJECT_DIR/pids"

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# 检查 Python 环境
check_python() {
    if command -v python3 &>/dev/null; then
        PYTHON=python3
    elif command -v python &>/dev/null; then
        PYTHON=python
    else
        echo -e "${RED}错误: 未找到 Python${NC}"
        exit 1
    fi
}

# 初始化数据库
init_db() {
    if [ ! -f "$PROJECT_DIR/database/learn.db" ]; then
        echo -e "${YELLOW}数据库不存在，正在初始化...${NC}"
        cd "$PROJECT_DIR"
        $PYTHON backend/migrate.py
    fi
}

# 启动后端
start_backend() {
    if [ -f "$BACKEND_PID_FILE" ] && kill -0 $(cat "$BACKEND_PID_FILE") 2>/dev/null; then
        echo -e "${YELLOW}后端已在运行 (PID: $(cat $BACKEND_PID_FILE))${NC}"
        return
    fi

    echo -e "${GREEN}启动后端服务 (端口 $BACKEND_PORT)...${NC}"
    cd "$PROJECT_DIR"
    nohup $PYTHON -c "import sys; sys.path.insert(0, '.'); from backend.app.main import app; import uvicorn; uvicorn.run(app, host='0.0.0.0', port=$BACKEND_PORT)" \
        > "$LOG_DIR/backend.log" 2>&1 &
    echo $! > "$BACKEND_PID_FILE"
    echo -e "${GREEN}后端已启动 (PID: $!)${NC}"
}

# 停止后端
stop_backend() {
    if [ -f "$BACKEND_PID_FILE" ]; then
        PID=$(cat "$BACKEND_PID_FILE")
        if kill -0 "$PID" 2>/dev/null; then
            echo -e "${YELLOW}停止后端 (PID: $PID)...${NC}"
            kill "$PID"
            rm -f "$BACKEND_PID_FILE"
        else
            rm -f "$BACKEND_PID_FILE"
        fi
    fi
}

# 显示状态
show_status() {
    echo "=========================================="
    echo "  中考模拟卷学习系统 - 服务状态"
    echo "=========================================="

    if [ -f "$BACKEND_PID_FILE" ] && kill -0 $(cat "$BACKEND_PID_FILE") 2>/dev/null; then
        echo -e "后端: ${GREEN}运行中${NC} (PID: $(cat $BACKEND_PID_FILE), 端口: $BACKEND_PORT)"
    else
        echo -e "后端: ${RED}未运行${NC}"
    fi

    if [ -d "$PROJECT_DIR/frontend/dist" ]; then
        echo -e "前端: ${GREEN}已构建${NC} (由FastAPI服务)"
    else
        echo -e "前端: ${RED}未构建${NC} (需要在Windows上 npm run build 后上传 dist)"
    fi

    echo "=========================================="
    echo "访问地址: http://服务器IP:$BACKEND_PORT"
    echo "=========================================="
}

# 主函数
main() {
    check_python

    case "$1" in
        start)
            init_db
            start_backend
            show_status
            ;;
        stop)
            stop_backend
            echo -e "${GREEN}服务已停止${NC}"
            ;;
        restart)
            stop_backend
            sleep 2
            init_db
            start_backend
            show_status
            ;;
        status)
            show_status
            ;;
        *)
            echo "用法: $0 {start|stop|restart|status}"
            exit 1
            ;;
    esac
}

main "$@"
