import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ai_engine.registry import list_algorithms
from app.api.v1.deps import get_current_user, get_db
from app.application.services.ai_engine_service import run_prediction, run_training
from app.application.services.project_service import get_project_or_404
from app.domain.models import Experiment, ExperimentRun, Project, User
from app.domain.models.enums import BackendType
from app.infrastructure.storage import ObjectStorage, get_storage
from app.schemas.ai import (
    AlgorithmInfo,
    ExperimentRunResponse,
    PredictRequest,
    PredictResponse,
    TrainRequest,
)

router = APIRouter(prefix="/ai", tags=["ai"])


def _get_storage() -> ObjectStorage:
    return get_storage()


@router.get("/algorithms", response_model=list[AlgorithmInfo])
def algorithms() -> list[AlgorithmInfo]:
    return [
        AlgorithmInfo(
            name=spec.name,
            display_name=spec.display_name,
            category=spec.category,
            task_type=spec.task_type,
            default_hyperparameters=spec.default_hyperparameters,
        )
        for spec in list_algorithms()
    ]


@router.post("/train", response_model=ExperimentRunResponse, status_code=201)
def train(
    payload: TrainRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    storage: ObjectStorage = Depends(_get_storage),
) -> ExperimentRunResponse:
    project = get_project_or_404(db, current_user.organization_id, payload.project_id)
    run = run_training(db, storage, project, payload)
    return run


@router.post("/predict", response_model=PredictResponse)
def predict(
    payload: PredictRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    storage: ObjectStorage = Depends(_get_storage),
) -> PredictResponse:
    predictions = run_prediction(
        db, storage, current_user.organization_id, payload.experiment_run_id, payload.records
    )
    return PredictResponse(predictions=predictions)


@router.get("/models", response_model=list[ExperimentRunResponse])
def models(
    project_id: uuid.UUID | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ExperimentRunResponse]:
    stmt = (
        select(ExperimentRun)
        .join(Experiment, ExperimentRun.experiment_id == Experiment.id)
        .join(Project, Experiment.project_id == Project.id)
        .where(
            Project.organization_id == current_user.organization_id,
            ExperimentRun.backend_type == BackendType.CLASSICAL,
        )
        .order_by(ExperimentRun.created_at.desc())
    )
    if project_id is not None:
        stmt = stmt.where(Project.id == project_id)
    return list(db.execute(stmt).scalars().all())
