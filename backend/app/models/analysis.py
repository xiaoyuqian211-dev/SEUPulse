from sqlalchemy import Boolean, Column, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import relationship

from app.core.database import Base


class NoteAnalysis(Base):
    __tablename__ = "note_analysis"

    id = Column(Integer, primary_key=True, index=True)
    note_id = Column(Integer, ForeignKey("notes.id"), unique=True, nullable=False)
    ocr_text = Column(Text, default="")
    image_summary = Column(Text, default="")
    image_analysis = Column(JSON, default=list)
    topic = Column(String(80), index=True)
    sentiment = Column(String(40), index=True)
    risk_level = Column(String(40), index=True)
    campus_related = Column(Boolean, default=True)
    importance_score = Column(Float, default=0.0)
    multimodal_score = Column(Float, default=0.0)
    heat_score = Column(Float, default=0.0)
    summary = Column(Text, default="")
    fused_text = Column(Text, default="")

    note = relationship("Note", back_populates="analysis")
