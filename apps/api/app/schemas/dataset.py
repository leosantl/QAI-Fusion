import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DatasetVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    dataset_id: uuid.UUID
    version_number: int
    row_count: int
    column_count: int
    checksum_sha256: str
    is_valid: bool
    validation_report_json: dict | None
    created_at: datetime


class DatasetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    name: str
    description: str | None
    created_at: datetime
    versions: list[DatasetVersionResponse] = []
