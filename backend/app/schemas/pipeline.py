from datetime import datetime

from pydantic import BaseModel, ConfigDict


class PipelineLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    run_id: str
    agent_name: str
    stage: str | None = None
    status: str
    message: str
    input_count: int | None = None
    output_count: int | None = None
    duration_ms: float | None = None
    created_at: datetime | None = None
