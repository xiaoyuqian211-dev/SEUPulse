from sqlalchemy import Column, DateTime, Integer, JSON, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base


class Note(Base):
    __tablename__ = "notes"

    id = Column(Integer, primary_key=True, index=True)
    note_id = Column(String(80), unique=True, index=True, nullable=False)
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=True)
    comments = Column(JSON, default=list)
    images = Column(JSON, default=list)
    like_count = Column(Integer, default=0)
    comment_count = Column(Integer, default=0)
    collect_count = Column(Integer, default=0)
    publish_time = Column(DateTime, nullable=True, index=True)
    platform = Column(String(80), default="offline")
    raw_payload = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    analysis = relationship(
        "NoteAnalysis",
        back_populates="note",
        uselist=False,
        cascade="all, delete-orphan",
    )
