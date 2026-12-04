import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.application.services.dataset_validation import validate_csv_bytes
from app.domain.models import Dataset, DatasetVersion, Project
from app.infrastructure.storage import ObjectStorage


def upload_dataset(
    db: Session,
    storage: ObjectStorage,
    project: Project,
    *,
    name: str,
    description: str | None,
    raw_bytes: bytes,
    existing_dataset_id: uuid.UUID | None = None,
) -> DatasetVersion:
    if existing_dataset_id is not None:
        dataset = db.get(Dataset, existing_dataset_id)
        if dataset is None or dataset.project_id != project.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Dataset não encontrado"
            )
    else:
        dataset = Dataset(project_id=project.id, name=name, description=description)
        db.add(dataset)
        db.flush()

    next_version_number = (
        max((v.version_number for v in dataset.versions), default=0) + 1
    )

    validation = validate_csv_bytes(raw_bytes)
    storage_key = f"datasets/{dataset.id}/v{next_version_number}.csv"
    storage_path = storage.save_bytes(storage_key, raw_bytes)

    version = DatasetVersion(
        dataset_id=dataset.id,
        version_number=next_version_number,
        storage_path=storage_path,
        row_count=validation.row_count,
        column_count=validation.column_count,
        schema_json=validation.schema,
        checksum_sha256=validation.checksum_sha256,
        is_valid=validation.is_valid,
        validation_report_json=validation.report,
    )
    db.add(version)
    db.commit()
    db.refresh(version)
    return version


def list_datasets_for_project(db: Session, project: Project) -> list[Dataset]:
    stmt = (
        select(Dataset)
        .where(Dataset.project_id == project.id)
        .options(selectinload(Dataset.versions))
        .order_by(Dataset.created_at.desc())
    )
    return list(db.execute(stmt).scalars().all())


def get_dataset_or_404(db: Session, organization_id: uuid.UUID, dataset_id: uuid.UUID) -> Dataset:
    stmt = (
        select(Dataset)
        .join(Project, Dataset.project_id == Project.id)
        .where(Dataset.id == dataset_id, Project.organization_id == organization_id)
        .options(selectinload(Dataset.versions))
    )
    dataset = db.execute(stmt).scalar_one_or_none()
    if dataset is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset não encontrado")
    return dataset


def revalidate_latest_version(
    db: Session, storage: ObjectStorage, dataset: Dataset
) -> DatasetVersion:
    if not dataset.versions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Dataset não possui versões"
        )
    latest = max(dataset.versions, key=lambda v: v.version_number)
    raw_bytes = storage.read_bytes(_storage_key_from_path(latest.storage_path, dataset.id, latest.version_number))
    validation = validate_csv_bytes(raw_bytes)

    latest.row_count = validation.row_count
    latest.column_count = validation.column_count
    latest.schema_json = validation.schema
    latest.is_valid = validation.is_valid
    latest.validation_report_json = validation.report
    db.commit()
    db.refresh(latest)
    return latest


def _storage_key_from_path(storage_path: str, dataset_id: uuid.UUID, version_number: int) -> str:
    # Local storage returns the full filesystem path; MinIO returns an s3:// URI.
    # Both already use the deterministic key the writer used, so recompute it
    # instead of trying to parse the backend-specific path format.
    return f"datasets/{dataset_id}/v{version_number}.csv"
