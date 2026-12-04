from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.v1.deps import get_current_user, get_db
from app.application.services.hybrid_service import run_hybrid_experiment
from app.application.services.project_service import get_project_or_404
from app.domain.models import User
from app.infrastructure.storage import ObjectStorage, get_storage
from app.schemas.hybrid import HybridRunRequest, HybridRunResponse

router = APIRouter(prefix="/hybrid", tags=["hybrid"])


def _get_storage() -> ObjectStorage:
    return get_storage()


@router.post("/run", response_model=HybridRunResponse, status_code=201)
def run(
    payload: HybridRunRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    storage: ObjectStorage = Depends(_get_storage),
) -> HybridRunResponse:
    project = get_project_or_404(db, current_user.organization_id, payload.project_id)
    experiment, runs, comparison_summary = run_hybrid_experiment(db, storage, project, payload)
    return HybridRunResponse(
        experiment_id=experiment.id,
        mode=payload.mode,
        runs=runs,
        comparison_summary=comparison_summary,
    )
