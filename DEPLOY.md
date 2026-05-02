# CentOS 7 部署指南

## 1. 安装 Python 3.11

```bash
# 安装编译依赖
yum install -y gcc make zlib-devel bzip2 bzip2-devel readline-devel sqlite-devel \
    openssl11 openssl11-devel tk-devel libffi-devel wget

# 下载 Python 3.11
cd /tmp
wget https://repo.huaweicloud.com/python/3.11.0/Python-3.11.0.tgz

# 编译安装（注意指定 openssl11）
tar xzf Python-3.11.0.tgz
cd Python-3.11.0
export CFLAGS="-I/usr/include/openssl11"
export LDFLAGS="-L/usr/lib64/openssl11"
export PKG_CONFIG_PATH="/usr/lib64/openssl11/pkgconfig"
./configure --prefix=/usr/local/python311 --enable-optimizations --with-openssl=/usr
make -j4
make altinstall

# 创建软链接
ln -sf /usr/local/python311/bin/python3.11 /usr/bin/python3
ln -sf /usr/local/python311/bin/pip3.11 /usr/bin/pip3

# 验证
python3 --version  # 应显示 3.11.x
python3 -c "import ssl; print(ssl.OPENSSL_VERSION)"  # 应显示 OpenSSL 1.1.1
```

## 2. 上传项目

```bash
# 在 Windows 上打包（排除 node_modules 和 dist）
cd C:\project
tar czf learn-system-new.tar.gz --exclude=node_modules --exclude=frontend/dist learn-system-new

# 上传到服务器
scp learn-system-new.tar.gz root@服务器IP:/opt/

# 在服务器解压
cd /opt
tar xzf learn-system-new.tar.gz
```

## 3. 上传试卷数据

试卷数据放在项目的 `data` 目录下：

```bash
# 在 Windows 上打包试卷数据
cd C:\project\learn-system
tar czf exam-data.tar.gz 化学 历史 政治 数学 物理 英语 语文 其他 "广东省广州市中考模拟卷（答案html）"

# 上传到服务器
scp exam-data.tar.gz root@服务器IP:/opt/learn-system-new/

# 解压到 data 目录
cd /opt/learn-system-new
mkdir -p data
cd data
tar xzf ../exam-data.tar.gz
```

## 4. 导入数据库

**不要**直接复制 Windows 上的 `learn.db`（SQLite 版本不兼容）。使用 dump 导入：

```bash
# 上传 dump.sql 到服务器
scp dump.sql root@服务器IP:/opt/learn-system-new/

# 在服务器上导入
cd /opt/learn-system-new
python3 import_dump.py dump.sql database/learn.db
```

> `dump.sql` 在 Windows 项目目录下已生成。如果需要重新导出：
> ```bash
> sqlite3 database/learn.db .dump > dump.sql
> ```

## 5. 构建前端（在 Windows 上）

前端需要在 Windows 上构建，然后上传 dist 目录：

```bash
# 在 Windows 上
cd C:\project\learn-system-new\frontend
npm run build
```

构建产物在 `frontend/dist/`，上传到服务器：

```bash
# 打包
cd C:\project\learn-system-new
tar czf frontend-dist.tar.gz frontend/dist

# 上传
scp frontend-dist.tar.gz root@服务器IP:/opt/learn-system-new/

# 解压
cd /opt/learn-system-new
tar xzf frontend-dist.tar.gz
```

## 6. 安装 Python 依赖

```bash
cd /opt/learn-system-new
pip3 install -r backend/requirements.txt
```

## 7. 配置环境变量

```bash
cat > .env << 'EOF'
AI_PROVIDER=openai
AI_API_KEY=你的key
AI_BASE_URL=https://你的API地址
AI_MODEL=你的模型名称

EMBEDDING_PROVIDER=openai
EMBEDDING_API_KEY=你的key
EMBEDDING_BASE_URL=https://api.siliconflow.cn/v1
EMBEDDING_MODEL=Qwen/Qwen3-Embedding-8B
EOF
```

## 8. 启动服务

```bash
cd /opt/learn-system-new

# 生产模式（仅后端，前端由 FastAPI 服务）
python3 start.py start

# 查看状态
python3 start.py status

# 停止
python3 start.py stop
```

访问地址：`http://服务器IP:8080`

## 9. 设置开机自启（可选）

```bash
cat > /etc/systemd/system/learn-system.service << 'EOF'
[Unit]
Description=Learn System
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/learn-system-new
ExecStart=/usr/bin/python3 /opt/learn-system-new/start.py start
ExecStop=/usr/bin/python3 /opt/learn-system-new/start.py stop
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable learn-system
systemctl start learn-system
systemctl status learn-system
```

## 10. 防火墙 / 安全组

```bash
# 本地防火墙
firewall-cmd --permanent --add-port=8080/tcp
firewall-cmd --reload

# 阿里云安全组：在控制台放行 8080 端口
```

## 常见问题

### 试卷链接打不开
检查 data 目录：`python3 -c "from backend.app.config import DATA_DIR; print(DATA_DIR)"`

### 端口被占用
```bash
netstat -tlnp | grep 8080
kill -9 PID
```

### FTS5 语法错误
数据库不能从 Windows 直接复制。必须用 `import_dump.py` 导入。

### 前端页面空白
确认 `frontend/dist/` 目录存在且包含 `index.html`。
