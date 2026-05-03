from sqlalchemy import Column, DateTime, Float, Integer, JSON, String, Text
from sqlalchemy.sql import func

from app.core.database import Base


class HotTopic(Base):
    __tablename__ = "hot_topics"

    id = Column(Integer, primary_key=True, index=True)
    topic_id = Column(String(80), unique=True, index=True, nullable=False)
    topic_name = Column(String(255), nullable=False)
    category = Column(String(80), index=True)
    summary = Column(Text, default="")
    heat_score = Column(Float, default=0.0, index=True)
    note_count = Column(Integer, default=0)
    sentiment_distribution = Column(JSON, default=dict)
    risk_level = Column(String(40), index=True)
    representative_image = Column(String(512), nullable=True)
    note_ids = Column(JSON, default=list)
    reason_analysis = Column(Text, default="")
    risk_explanation = Column(Text, default="")
    suggested_department = Column(String(255), default="")
    action_suggestion = Column(Text, default="")
    keywords = Column(JSON, default=list)
    llm_provider = Column(String(80), default="mock")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
