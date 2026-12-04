import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.api.v1.deps import get_current_user, get_db
from app.application.services.dataset_service import (
    get_dataset_or_404,
    list_datasets_for_project,
    revalidate_latest_version,
    upload_dataset,
)
from app.application.services.project_service import get_project_or_404
from app.core.config import get_settings
from app.domain.models import User
from app.infrastructure.storage import ObjectStorage, get_storage
from app.schemas.dataset import DatasetResponse, DatasetVersionResponse

router = APIRouter(prefix="/datasets", tags=["datasets"])


def _get_storage() -> ObjectStorage:
    return get_storage()


@router.post(
    "/upload", response_model=DatasetVersionResponse, status_code=status.HTTP_201_CREATED
)
async def upload(
    project_id: uuid.UUID = Form(...),
    name: str = Form(...),
    description: str | None = Form(default=None),
    dataset_id: uuid.UUID | None = Form(default=None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    storage: ObjectStorage = Depends(_get_storage),
) -> DatasetVersionResponse:
    settings = get_settings()
    project = get_project_or_404(db, current_user.organization_id, project_id)

    raw_bytes = await file.read()
    max_bytes = settings.max_dataset_upload_mb * 1024 * 1024
    if len(raw_bytes) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Arquivo excede o limite de {settings.max_dataset_upload_mb}MB",
        )

    version = upload_dataset(
        db,
        storage,
        project,
        name=name,
        description=description,
        raw_bytes=raw_bytes,
        existing_dataset_id=dataset_id,
    )
    return version


@router.get("", response_model=list[DatasetResponse])
def list_all(
    project_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[DatasetResponse]:
    project = get_project_or_404(db, current_user.organization_id, project_id)
    return list_datasets_for_project(db, project)


@router.get("/{dataset_id}", response_model=DatasetResponse)
def get_one(
    dataset_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DatasetResponse:
    return get_dataset_or_404(db, current_user.organization_id, dataset_id)


@router.post("/{dataset_id}/validate", response_model=DatasetVersionResponse)
def validate(
    dataset_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    storage: ObjectStorage = Depends(_get_storage),
) -> DatasetVersionResponse:
    dataset = get_dataset_or_404(db, current_user.organization_id, dataset_id)
    return revalidate_latest_version(db, storage, dataset)
