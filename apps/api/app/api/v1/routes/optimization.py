from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.v1.deps import get_current_user, get_db
from app.application.services.optimization_service import run_maxcut_comparison
from app.application.services.project_service import get_project_or_404
from app.domain.models import User
from app.schemas.optimization import MaxCutRequest, MaxCutResponse

router = APIRouter(prefix="/optimization", tags=["optimization"])


@router.post("/maxcut", response_model=MaxCutResponse, status_code=201)
def maxcut(
    payload: MaxCutRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MaxCutResponse:
    project = get_project_or_404(db, current_user.organization_id, payload.project_id)
    experiment, classical_run, qaoa_run, ratio = run_maxcut_comparison(db, project, payload)
    return MaxCutResponse(
        experiment_id=experiment.id,
        classical_run=classical_run,
        qaoa_run=qaoa_run,
        approximation_ratio=ratio,
    )
