from sqlalchemy import Column, DateTime, Float, Integer, String, Text
from sqlalchemy.sql import func

from app.core.database import Base


class PipelineLog(Base):
    __tablename__ = "pipeline_logs"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(String(80), index=True, nullable=False)
    agent_name = Column(String(120), index=True, nullable=False)
    stage = Column(String(80), index=True, default="unknown")
    status = Column(String(40), index=True, nullable=False)
    message = Column(Text, default="")
    input_count = Column(Integer, nullable=True)
    output_count = Column(Integer, nullable=True)
    duration_ms = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
