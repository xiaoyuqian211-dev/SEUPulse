from collections.abc import Generator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

from app.core.config import settings


connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    future=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    future=True,
)

Base = declarative_base()


def get_db() -> Generator:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    ensure_pipeline_log_columns()
    ensure_hot_topic_columns()


def ensure_pipeline_log_columns() -> None:
    if not settings.DATABASE_URL.startswith("sqlite"):
        return

    inspector = inspect(engine)
    table_names = inspector.get_table_names()
    if "pipeline_logs" not in table_names:
        return

    existing_columns = {column["name"] for column in inspector.get_columns("pipeline_logs")}
    migrations = {
        "stage": "ALTER TABLE pipeline_logs ADD COLUMN stage VARCHAR(80) DEFAULT 'unknown'",
        "input_count": "ALTER TABLE pipeline_logs ADD COLUMN input_count INTEGER",
        "output_count": "ALTER TABLE pipeline_logs ADD COLUMN output_count INTEGER",
    }

    with engine.begin() as connection:
        for column_name, statement in migrations.items():
            if column_name not in existing_columns:
                connection.execute(text(statement))


def ensure_hot_topic_columns() -> None:
    if not settings.DATABASE_URL.startswith("sqlite"):
        return

    inspector = inspect(engine)
    table_names = inspector.get_table_names()
    if "hot_topics" not in table_names:
        return

    existing_columns = {column["name"] for column in inspector.get_columns("hot_topics")}
    migrations = {
        "reason_analysis": "ALTER TABLE hot_topics ADD COLUMN reason_analysis TEXT DEFAULT ''",
        "risk_explanation": "ALTER TABLE hot_topics ADD COLUMN risk_explanation TEXT DEFAULT ''",
        "suggested_department": "ALTER TABLE hot_topics ADD COLUMN suggested_department VARCHAR(255) DEFAULT ''",
        "action_suggestion": "ALTER TABLE hot_topics ADD COLUMN action_suggestion TEXT DEFAULT ''",
        "keywords": "ALTER TABLE hot_topics ADD COLUMN keywords JSON DEFAULT '[]'",
        "llm_provider": "ALTER TABLE hot_topics ADD COLUMN llm_provider VARCHAR(80) DEFAULT 'mock'",
    }

    with engine.begin() as connection:
        for column_name, statement in migrations.items():
            if column_name not in existing_columns:
                connection.execute(text(statement))
