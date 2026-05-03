from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from app.core.config import settings
from app.core.database import init_db


app = FastAPI(
    title=settings.PROJECT_NAME,
    version="0.1.0",
    description="离线数据驱动的东南大学校园热点多模态智能体分析原型。",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

settings.IMAGE_DIR.mkdir(parents=True, exist_ok=True)
settings.DATA_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/static/images", StaticFiles(directory=settings.IMAGE_DIR), name="images")
app.mount("/assets", StaticFiles(directory=settings.DATA_DIR), name="assets")
app.include_router(router)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/")
def root() -> dict[str, str]:
    return {"message": "SEU Hot Search Agent API", "docs": "/docs"}
