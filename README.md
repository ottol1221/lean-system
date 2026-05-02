# 中考模拟卷学习系统

广州市中考模拟卷在线学习平台，支持多学科试卷浏览、题目搜索、刷题模式和 AI 智能出题。

## 功能

- **多学科支持**：化学、物理、数学、语文、英语、历史、政治
- **试卷浏览**：按学科/年份查看试卷，原始 HTML 格式展示
- **题目搜索**：按题号、关键词搜索题目
- **刷题模式**：随机抽取选择题，支持即时判题
- **AI 出题**：基于真题语义匹配的 few-shot 示例，调用大模型生成新题
- **答案查看**：支持答案 HTML 片段展示，含图片和公式

## 技术栈

| 层 | 技术 |
|---|------|
| 后端 | Python 3.11、FastAPI、SQLite、uvicorn |
| 前端 | Vue 3、Vite、TypeScript、Tailwind CSS |
| AI | Provider-agnostic（Claude / OpenAI / Gemini），嵌入向量语义搜索 |

## 快速开始

### Windows

```bash
# 安装依赖
pip install -r backend/requirements.txt
cd frontend && npm install && npm run build && cd ..

# 启动
python start.py start
# 访问 http://localhost:8080
```

### Linux / CentOS 7

```bash
pip3 install -r backend/requirements.txt
python3 start.py start
```

### Docker

```bash
docker compose up -d --build
# 访问 http://localhost:8080
```

## 配置

复制 `.env.example` 为 `.env`，填入 API 密钥：

```env
# AI 生成模型
AI_PROVIDER=openai
AI_API_KEY=your_key
AI_BASE_URL=https://your_api_endpoint/v1
AI_MODEL=your_model

# 嵌入模型（用于语义搜索）
EMBEDDING_PROVIDER=openai
EMBEDDING_API_KEY=your_key
EMBEDDING_BASE_URL=https://api.siliconflow.cn/v1
EMBEDDING_MODEL=Qwen/Qwen3-Embedding-8B
```

## 项目结构

```
learn-system-new/
├── backend/
│   ├── app/
│   │   ├── main.py          # FastAPI 入口
│   │   ├── config.py        # 配置
│   │   ├── database.py      # 数据库初始化
│   │   ├── models.py        # Pydantic 模型
│   │   ├── routers/         # API 路由
│   │   └── services/        # 业务逻辑（解析、AI、嵌入）
│   ├── migrate.py           # 数据迁移脚本
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── views/           # 页面组件
│       ├── components/      # 通用组件
│       └── composables/     # API 调用
├── data/                    # 试卷 HTML 文件（不入版本控制）
├── database/                # SQLite 数据库（不入版本控制）
├── start.py                 # 跨平台启动脚本
├── start.sh                 # CentOS 启动脚本
└── docker-compose.yml
```

## 数据导入

试卷数据为原始 HTML 文件，按学科放在 `data/` 目录下。首次启动时自动初始化数据库结构，试卷数据需通过 `backend/migrate.py` 导入：

```bash
python3 backend/migrate.py           # 导入试卷
python3 backend/migrate.py --embeddings  # 导入并生成嵌入向量
```

## API

| 端点 | 说明 |
|------|------|
| `GET /api/subjects` | 学科列表 |
| `GET /api/subjects/{id}/papers` | 试卷列表 |
| `GET /api/subjects/{id}/questions/search` | 题目搜索 |
| `GET /api/subjects/{id}/questions/quiz` | 随机刷题 |
| `POST /api/subjects/{id}/questions/generate` | AI 出题 |
| `GET /api/subjects/{id}/topics` | 知识点列表 |
