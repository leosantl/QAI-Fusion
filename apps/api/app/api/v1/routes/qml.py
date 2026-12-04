from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.v1.deps import get_current_user, get_db
from app.application.services.project_service import get_project_or_404
from app.application.services.qml_service import run_kernel_comparison
from app.domain.models import User
from app.infrastructure.storage import ObjectStorage, get_storage
from app.schemas.qml import CompareKernelsRequest, CompareKernelsResponse

router = APIRouter(prefix="/qml", tags=["qml"])


def _get_storage() -> ObjectStorage:
    return get_storage()


@router.post("/compare-kernels", response_model=CompareKernelsResponse, status_code=201)
def compare_kernels(
    payload: CompareKernelsRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    storage: ObjectStorage = Depends(_get_storage),
) -> CompareKernelsResponse:
    project = get_project_or_404(db, current_user.organization_id, payload.project_id)
    experiment, runs, extra_by_run = run_kernel_comparison(db, storage, project, payload)
    return CompareKernelsResponse(experiment_id=experiment.id, runs=runs, extra_by_run=extra_by_run)
