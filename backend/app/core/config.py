from pathlib import Path
import os


class Settings:
    PROJECT_NAME = "基于多模态大模型智能体的东南大学热搜榜挖掘系统"

    BACKEND_DIR = Path(__file__).resolve().parents[2]
    PROJECT_ROOT = BACKEND_DIR.parent
    DATA_DIR = BACKEND_DIR / "data"
    IMAGE_DIR = DATA_DIR / "images"
    RAW_NOTES_PATH = os.getenv("RAW_NOTES_PATH", "data/raw_notes.jsonl").strip()
    RAW_DATA_FILE = Path(RAW_NOTES_PATH)
    DATABASE_FILE = BACKEND_DIR / "seu_hotsearch.db"

    DATABASE_URL = os.getenv(
        "DATABASE_URL",
        "sqlite:///" + str(DATABASE_FILE).replace("\\", "/"),
    )

    OCR_PROVIDER = os.getenv("OCR_PROVIDER", "hybrid").strip().lower()
    ENABLE_REAL_OCR = os.getenv("ENABLE_REAL_OCR", "false").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }
    LLM_PROVIDER = os.getenv("LLM_PROVIDER", "mock").strip().lower()
    LLM_API_BASE = os.getenv("LLM_API_BASE", "").strip()
    LLM_API_KEY = os.getenv("LLM_API_KEY", "").strip()
    LLM_MODEL_NAME = os.getenv("LLM_MODEL_NAME", "").strip()
    LLM_TIMEOUT_SECONDS = int(os.getenv("LLM_TIMEOUT_SECONDS", "60"))
    LLM_MAX_RETRIES = int(os.getenv("LLM_MAX_RETRIES", "2"))
    LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.3"))

    CORS_ORIGINS = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173",
        ).split(",")
        if origin.strip()
    ]

    RANKING_WEIGHTS = {
        "interaction": 0.35,
        "freshness": 0.20,
        "semantic": 0.20,
        "risk": 0.15,
        "multimodal": 0.10,
    }


settings = Settings()
