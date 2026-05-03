from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class HotTopicOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    topic_id: str
    topic_name: str
    category: str
    summary: str
    heat_score: float
    note_count: int
    sentiment_distribution: dict[str, int]
    risk_level: str
    representative_image: str | None = None
    representative_image_url: str | None = None
    reason_analysis: str | None = ""
    risk_explanation: str | None = ""
    suggested_department: str | None = ""
    action_suggestion: str | None = ""
    keywords: list[str] = []
    llm_provider: str | None = "mock"
    created_at: datetime | None = None


class TopicDetailOut(HotTopicOut):
    notes: list[dict[str, Any]]
    ocr_texts: list[str]
    image_analysis: list[dict[str, Any]]
