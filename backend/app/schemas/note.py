from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class NoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    note_id: str
    title: str
    content: str | None = None
    comments: list[str] = []
    images: list[str] = []
    image_urls: list[str] = []
    like_count: int
    comment_count: int
    collect_count: int
    publish_time: datetime | None = None
    platform: str
    analysis: dict[str, Any] | None = None
