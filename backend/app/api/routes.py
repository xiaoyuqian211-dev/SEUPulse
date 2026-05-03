from typing import Any
from types import SimpleNamespace
from pathlib import Path

from fastapi import APIRouter, Body, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.models.hot_topic import HotTopic
from app.models.note import Note
from app.models.pipeline_log import PipelineLog
from app.pipeline.pipeline_runner import PipelineRunner
from app.services.data_loader import OfflineDataLoaderAgent
from app.services.evaluation_service import EvaluationService
from app.services.llm_service import get_llm_service, llm_status
from app.services.report_service import ReportGenerationAgent

router = APIRouter(prefix="/api")


def existing_image_path(path: str | None) -> str | None:
    if not path:
        return None
    normalized = path.replace("\\", "/").strip()
    if normalized.startswith(("http://", "https://")):
        return normalized

    raw = Path(normalized.lstrip("/"))
    candidates: list[Path] = []
    if raw.is_absolute():
        candidates.append(raw)
    else:
        candidates.extend(
            [
                settings.PROJECT_ROOT / raw,
                settings.BACKEND_DIR / raw,
                settings.DATA_DIR / raw,
            ]
        )
        if normalized.startswith("backend/data/"):
            candidates.append(settings.PROJECT_ROOT / normalized)
        if normalized.startswith("data/"):
            candidates.append(settings.BACKEND_DIR / normalized)
        if normalized.startswith("/assets/"):
            candidates.append(settings.DATA_DIR / normalized.removeprefix("/assets/"))
        if normalized.startswith("assets/"):
            candidates.append(settings.DATA_DIR / normalized.removeprefix("assets/"))
        if normalized.startswith("images/"):
            candidates.append(settings.DATA_DIR / normalized)
        candidates.append(settings.IMAGE_DIR / raw.name)

    for candidate in candidates:
        if candidate.exists() and candidate.is_file():
            return normalized.lstrip("/")
    return None


def pick_representative_image(notes: list[Note]) -> str | None:
    for note in notes:
        for image in note.images or []:
            existing = existing_image_path(image)
            if existing:
                return existing
    return None


def image_url(path: str | None) -> str | None:
    if not path:
        return None
    normalized = path.replace("\\", "/").strip()
    if normalized.startswith(("http://", "https://")):
        return normalized

    normalized = normalized.lstrip("/")
    if normalized.startswith("backend/data/"):
        normalized = normalized.removeprefix("backend/data/")
    elif normalized.startswith("data/"):
        normalized = normalized.removeprefix("data/")
    elif normalized.startswith("assets/"):
        return f"/{normalized}"
    elif normalized.startswith("static/images/"):
        normalized = "images/" + normalized.removeprefix("static/images/")
    elif not normalized.startswith("images/"):
        normalized = f"images/{Path(normalized).name}"

    return f"/assets/{normalized}"


def serialize_analysis(note: Note) -> dict[str, Any] | None:
    analysis = note.analysis
    if not analysis:
        return None
    return {
        "ocr_text": analysis.ocr_text,
        "image_summary": analysis.image_summary,
        "image_analysis": analysis.image_analysis or [],
        "topic": analysis.topic,
        "sentiment": analysis.sentiment,
        "risk_level": analysis.risk_level,
        "campus_related": analysis.campus_related,
        "importance_score": round(analysis.importance_score or 0, 2),
        "multimodal_score": round(analysis.multimodal_score or 0, 2),
        "heat_score": round(analysis.heat_score or 0, 2),
        "summary": analysis.summary,
        "fused_text": analysis.fused_text,
    }


def serialize_note(note: Note) -> dict[str, Any]:
    return {
        "id": note.id,
        "note_id": note.note_id,
        "title": note.title,
        "content": note.content,
        "comments": note.comments or [],
        "images": note.images or [],
        "image_urls": [image_url(path) for path in (note.images or [])],
        "like_count": note.like_count,
        "comment_count": note.comment_count,
        "collect_count": note.collect_count,
        "publish_time": note.publish_time.isoformat(sep=" ") if note.publish_time else None,
        "platform": note.platform,
        "analysis": serialize_analysis(note),
    }


def serialize_topic(topic: HotTopic, representative_image: str | None = None) -> dict[str, Any]:
    keywords = topic.keywords or []
    if isinstance(keywords, str):
        try:
            import json

            keywords = json.loads(keywords)
        except Exception:
            keywords = [keywords] if keywords else []
    representative_image = representative_image or existing_image_path(topic.representative_image)
    return {
        "id": topic.id,
        "topic_id": topic.topic_id,
        "topic_name": topic.topic_name,
        "category": topic.category,
        "summary": topic.summary,
        "heat_score": round(topic.heat_score or 0, 2),
        "note_count": topic.note_count,
        "sentiment_distribution": topic.sentiment_distribution or {},
        "risk_level": topic.risk_level,
        "representative_image": representative_image,
        "representative_image_url": image_url(representative_image),
        "reason_analysis": topic.reason_analysis or "",
        "risk_explanation": topic.risk_explanation or "",
        "suggested_department": topic.suggested_department or "",
        "action_suggestion": topic.action_suggestion or "",
        "keywords": keywords,
        "llm_provider": topic.llm_provider or "mock",
        "created_at": topic.created_at.isoformat() if topic.created_at else None,
    }


@router.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "service": settings.PROJECT_NAME,
        "database": settings.DATABASE_URL,
    }


@router.get("/dataset/source")
def dataset_source(db: Session = Depends(get_db)) -> dict[str, Any]:
    info = OfflineDataLoaderAgent().source_info()
    return {
        **info,
        "current_notes_count": db.query(Note).count(),
    }


@router.post("/pipeline/run")
def run_pipeline(db: Session = Depends(get_db)) -> dict[str, Any]:
    runner = PipelineRunner()
    try:
        return runner.run(db)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/hotlist")
def hotlist(
    limit: int = Query(10, ge=1, le=50),
    category: str | None = None,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    query = db.query(HotTopic)
    if category:
        query = query.filter(HotTopic.category == category)
    topics = query.order_by(HotTopic.heat_score.desc()).limit(limit).all()
    items = []
    for topic in topics:
        related_notes = db.query(Note).filter(Note.id.in_(topic.note_ids or [])).all() if topic.note_ids else []
        items.append(serialize_topic(topic, pick_representative_image(related_notes)))
    return {"items": items, "total": len(topics)}


@router.get("/topics/{topic_id}")
def topic_detail(topic_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    topic = db.query(HotTopic).filter(HotTopic.topic_id == topic_id).one_or_none()
    if not topic:
        raise HTTPException(status_code=404, detail="热点话题不存在")

    notes = []
    if topic.note_ids:
        notes = db.query(Note).filter(Note.id.in_(topic.note_ids)).all()
        order = {note_id: idx for idx, note_id in enumerate(topic.note_ids)}
        notes.sort(key=lambda note: order.get(note.id, 9999))

    serialized_notes = [serialize_note(note) for note in notes]
    ocr_texts = [
        note["analysis"]["ocr_text"]
        for note in serialized_notes
        if note.get("analysis") and note["analysis"].get("ocr_text")
    ]
    image_analysis = []
    for note in serialized_notes:
        if note.get("analysis"):
            image_analysis.extend(note["analysis"].get("image_analysis") or [])

    representative_image = pick_representative_image(notes)

    return {
        **serialize_topic(topic, representative_image),
        "notes": serialized_notes,
        "ocr_texts": ocr_texts,
        "image_analysis": image_analysis,
    }


@router.get("/risk-topics")
def risk_topics(db: Session = Depends(get_db)) -> dict[str, Any]:
    topics = (
        db.query(HotTopic)
        .filter(HotTopic.risk_level.in_(["medium", "high"]))
        .order_by(HotTopic.heat_score.desc())
        .all()
    )
    items = []
    for topic in topics:
        related_notes = db.query(Note).filter(Note.id.in_(topic.note_ids or [])).all() if topic.note_ids else []
        items.append(serialize_topic(topic, pick_representative_image(related_notes)))
    return {"items": items, "total": len(topics)}


@router.get("/summary/daily")
def daily_summary(db: Session = Depends(get_db)) -> dict[str, Any]:
    topics = db.query(HotTopic).order_by(HotTopic.heat_score.desc()).all()
    try:
        return ReportGenerationAgent().generate(topics)
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/evaluation/summary")
def evaluation_summary(db: Session = Depends(get_db)) -> dict[str, Any]:
    return EvaluationService(db).build_summary()


@router.get("/llm/status")
def llm_status_api() -> dict[str, Any]:
    return llm_status()


@router.post("/llm/test")
def llm_test(payload: dict[str, Any] | None = Body(default=None)) -> dict[str, Any]:
    payload = payload or {}
    topic = SimpleNamespace(
        topic_name=payload.get("topic_name") or "图书馆座位预约",
        category=payload.get("category") or "图书馆",
        heat_score=72.5,
        note_count=1,
        risk_level="medium",
        sentiment_distribution={"negative": 1},
        keywords=["图书馆", "座位", "预约", "自习"],
    )
    note = SimpleNamespace(
        id=1,
        note_id="llm_test_note",
        title=topic.topic_name,
        content=payload.get("sample_text") or "最近很多同学反馈图书馆座位预约困难，期末阶段自习空间紧张。",
        comments=["座位确实很难约", "希望增加临时自习空间"],
        like_count=120,
        comment_count=18,
        collect_count=10,
    )
    analysis = SimpleNamespace(
        note_id=1,
        fused_text=note.content,
        ocr_text="图书馆 座位预约",
        image_summary="图片内容像是图书馆座位预约通知截图。",
    )
    service = get_llm_service()
    try:
        result = service.generate_topic_insight(topic, [note], [analysis])
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {
        "status": "ok",
        "llm_status": llm_status(),
        "result": result,
    }


@router.get("/notes")
def notes(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=300),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    total = db.query(Note).count()
    rows = (
        db.query(Note)
        .order_by(Note.publish_time.desc().nullslast())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "items": [serialize_note(note) for note in rows],
        "page": page,
        "page_size": page_size,
        "total": total,
    }


@router.get("/logs")
def logs(limit: int = Query(100, ge=1, le=300), db: Session = Depends(get_db)) -> dict[str, Any]:
    rows = db.query(PipelineLog).order_by(PipelineLog.id.desc()).limit(limit).all()
    return {
        "items": [
            {
                "id": row.id,
                "run_id": row.run_id,
                "agent_name": row.agent_name,
                "stage": row.stage,
                "status": row.status,
                "message": row.message,
                "input_count": row.input_count,
                "output_count": row.output_count,
                "duration_ms": round(row.duration_ms, 2) if row.duration_ms is not None else None,
                "created_at": row.created_at.isoformat() if row.created_at else None,
            }
            for row in rows
        ],
        "total": len(rows),
    }
