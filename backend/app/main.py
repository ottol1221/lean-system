"""
FastAPI应用入口
"""

from pathlib import Path
from dotenv import load_dotenv

# 加载 .env 文件
env_path = Path(__file__).parent.parent.parent / '.env'
load_dotenv(env_path)

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from .config import DATA_DIR, HOST, PORT, ROOT_DIR
from .database import init_db
from .routers import subjects, papers, questions, sections, answers, stats, ai_questions

app = FastAPI(title="中考模拟卷学习系统", version="1.0.0")

# CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(subjects.router, prefix="/api")
app.include_router(papers.router, prefix="/api")
app.include_router(questions.router, prefix="/api")
app.include_router(sections.router, prefix="/api")
app.include_router(answers.router, prefix="/api")
app.include_router(stats.router, prefix="/api")
app.include_router(ai_questions.router, prefix="/api")

# 挂载静态文件（原始HTML试卷和图片）
if DATA_DIR.exists():
    app.mount("/data", StaticFiles(directory=str(DATA_DIR)), name="data")

# 前端静态文件
FRONTEND_DIST = ROOT_DIR / "frontend" / "dist"


@app.on_event("startup")
async def startup():
    """启动时初始化数据库"""
    init_db()


@app.get("/")
async def root():
    if FRONTEND_DIST.exists():
        return FileResponse(str(FRONTEND_DIST / "index.html"))
    return {"message": "中考模拟卷学习系统 API", "version": "1.0.0"}


# SPA 路由：非 /api 和 /data 的请求返回 index.html
@app.middleware("http")
async def spa_fallback(request: Request, call_next):
    response = await call_next(request)
    # 只对 GET 请求且非静态资源做 fallback
    if response.status_code == 404 and request.method == "GET":
        path = request.url.path
        if not path.startswith("/api") and not path.startswith("/data") and FRONTEND_DIST.exists():
            return FileResponse(str(FRONTEND_DIST / "index.html"))
    return response


# 挂载前端静态资源（JS/CSS等）
if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="assets")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app.main:app", host=HOST, port=PORT, reload=True)
