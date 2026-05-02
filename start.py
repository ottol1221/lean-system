#!/usr/bin/env python3
"""
跨平台启动脚本
用法:
  python start.py start    - 启动服务（生产模式，前端由FastAPI服务）
  python start.py dev      - 启动服务（开发模式，前端独立服务）
  python start.py stop     - 停止服务
  python start.py restart  - 重启服务
  python start.py status   - 查看状态
"""

import subprocess
import sys
import os
import signal
import time
import socket

# 配置
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_PORT = 8080
FRONTEND_PORT = 8000
PID_DIR = os.path.join(PROJECT_DIR, "pids")
LOG_DIR = os.path.join(PROJECT_DIR, "logs")

os.makedirs(PID_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)


def is_port_in_use(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(('0.0.0.0', port))
            return False
        except socket.error:
            return True


def get_pid_by_port(port):
    try:
        if sys.platform == 'win32':
            result = subprocess.run(
                ['netstat', '-ano'], capture_output=True, text=True, encoding='utf-8', errors='ignore'
            )
            for line in result.stdout.split('\n'):
                if f':{port}' in line and 'LISTENING' in line:
                    parts = line.split()
                    if len(parts) >= 5:
                        return int(parts[-1])
        else:
            result = subprocess.run(['lsof', '-i', f':{port}', '-t'], capture_output=True, text=True)
            if result.stdout.strip():
                return int(result.stdout.strip().split('\n')[0])
    except (ValueError, subprocess.SubprocessError):
        pass
    return None


def save_pid(name, pid):
    with open(os.path.join(PID_DIR, f"{name}.pid"), 'w') as f:
        f.write(str(pid))


def load_pid(name):
    pid_file = os.path.join(PID_DIR, f"{name}.pid")
    if os.path.exists(pid_file):
        with open(pid_file, 'r') as f:
            try:
                return int(f.read().strip())
            except ValueError:
                return None
    return None


def is_process_running(pid):
    if pid is None:
        return False
    try:
        if sys.platform == 'win32':
            result = subprocess.run(
                ['tasklist', '/fi', f'PID eq {pid}'],
                capture_output=True, text=True, encoding='utf-8', errors='ignore'
            )
            return str(pid) in result.stdout
        else:
            os.kill(pid, 0)
            return True
    except (OSError, subprocess.SubprocessError):
        return False


def start_backend():
    if is_port_in_use(BACKEND_PORT):
        pid = get_pid_by_port(BACKEND_PORT)
        print(f"后端已在运行 (端口: {BACKEND_PORT}, PID: {pid})")
        return pid

    print(f"启动后端服务 (端口: {BACKEND_PORT})...")
    log_file = os.path.join(LOG_DIR, "backend.log")
    py = sys.executable
    cmd = f'{py} -c "import sys; sys.path.insert(0, \'.\'); from backend.app.main import app; import uvicorn; uvicorn.run(app, host=\'0.0.0.0\', port={BACKEND_PORT})"'

    if sys.platform == 'win32':
        process = subprocess.Popen(
            cmd, cwd=PROJECT_DIR,
            stdout=open(log_file, 'w'), stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
        )
    else:
        process = subprocess.Popen(
            cmd, cwd=PROJECT_DIR,
            stdout=open(log_file, 'w'), stderr=subprocess.STDOUT,
            shell=True, preexec_fn=os.setsid
        )

    save_pid("backend", process.pid)
    print(f"后端已启动 (PID: {process.pid})")
    return process.pid


def start_frontend():
    if is_port_in_use(FRONTEND_PORT):
        pid = get_pid_by_port(FRONTEND_PORT)
        print(f"前端已在运行 (端口: {FRONTEND_PORT}, PID: {pid})")
        return pid

    print(f"启动前端服务 (端口: {FRONTEND_PORT})...")
    log_file = os.path.join(LOG_DIR, "frontend.log")
    frontend_dir = os.path.join(PROJECT_DIR, "frontend")

    if sys.platform == 'win32':
        process = subprocess.Popen(
            ['npm', 'run', 'dev', '--', '--host', '0.0.0.0'],
            cwd=frontend_dir,
            stdout=open(log_file, 'w'), stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
        )
    else:
        process = subprocess.Popen(
            ['npm', 'run', 'dev', '--', '--host', '0.0.0.0'],
            cwd=frontend_dir,
            stdout=open(log_file, 'w'), stderr=subprocess.STDOUT,
            preexec_fn=os.setsid
        )

    save_pid("frontend", process.pid)
    print(f"前端已启动 (PID: {process.pid})")
    return process.pid


def stop_process(name, port):
    pid = get_pid_by_port(port)
    if pid is None:
        pid = load_pid(name)
    if pid and is_process_running(pid):
        print(f"停止{name} (PID: {pid})...")
        try:
            if sys.platform == 'win32':
                subprocess.run(['taskkill', '/F', '/PID', str(pid)], capture_output=True)
            else:
                os.kill(pid, signal.SIGTERM)
                time.sleep(1)
                if is_process_running(pid):
                    os.kill(pid, signal.SIGKILL)
        except (OSError, subprocess.SubprocessError):
            pass
    pid_file = os.path.join(PID_DIR, f"{name}.pid")
    if os.path.exists(pid_file):
        os.remove(pid_file)


def init_database():
    db_path = os.path.join(PROJECT_DIR, "database", "learn.db")
    if not os.path.exists(db_path):
        print("数据库不存在，正在初始化...")
        subprocess.run([sys.executable, os.path.join(PROJECT_DIR, "backend", "migrate.py")], cwd=PROJECT_DIR)


def show_status():
    frontend_dist = os.path.join(PROJECT_DIR, "frontend", "dist")
    print("=" * 50)
    print("  中考模拟卷学习系统 - 服务状态")
    print("=" * 50)

    backend_pid = get_pid_by_port(BACKEND_PORT)
    if backend_pid:
        print(f"后端: 运行中 (PID: {backend_pid}, 端口: {BACKEND_PORT})")
    else:
        print("后端: 未运行")

    if os.path.isdir(frontend_dist):
        print("前端: 已构建 (由FastAPI服务)")
    else:
        frontend_pid = get_pid_by_port(FRONTEND_PORT)
        if frontend_pid:
            print(f"前端: 运行中 (PID: {frontend_pid}, 端口: {FRONTEND_PORT})")
        else:
            print("前端: 未运行/未构建")

    print("=" * 50)
    print(f"访问地址: http://localhost:{BACKEND_PORT}")
    print("=" * 50)


def main():
    action = sys.argv[1].lower() if len(sys.argv) > 1 else "status"

    if action == "start":
        init_database()
        start_backend()
        print()
        show_status()

    elif action == "dev":
        init_database()
        start_backend()
        time.sleep(2)
        start_frontend()
        print()
        show_status()

    elif action == "stop":
        stop_process("frontend", FRONTEND_PORT)
        stop_process("backend", BACKEND_PORT)
        print("服务已停止")

    elif action == "restart":
        stop_process("frontend", FRONTEND_PORT)
        stop_process("backend", BACKEND_PORT)
        time.sleep(2)
        init_database()
        start_backend()
        print()
        show_status()

    elif action == "status":
        show_status()

    else:
        print("用法: python start.py [start|dev|stop|restart|status]")
        sys.exit(1)


if __name__ == "__main__":
    main()
