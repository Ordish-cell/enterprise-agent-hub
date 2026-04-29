from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.api.audit import router as audit_router
from app.api.documents import router as documents_router
from app.api.tasks import router as tasks_router
from app.core.config import get_settings
from app.db.session import init_db

settings = get_settings()
app = FastAPI(title=settings.app_name, version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(tasks_router)
app.include_router(documents_router)
app.include_router(audit_router)

STATIC_DIR = Path(__file__).resolve().parent / "static"
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "app": settings.app_name, "env": settings.app_env}


@app.get("/api/sample/prompts")
def sample_prompts() -> dict:
    return {
        "items": [
            "帮我分析 A 客户的续约风险，并生成一份明天销售会议可以用的沟通材料。",
            "根据本周 CRM升级项目的任务进度、会议纪要和风险记录，生成项目周报。",
            "整理最近 30 天用户反馈，并输出产品改进建议和优先级。",
            "统计上个月不同渠道的线索转化率，并生成销售运营复盘。",
        ]
    }


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")
