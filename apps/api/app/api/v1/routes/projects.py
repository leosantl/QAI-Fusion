import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.v1.deps import get_current_user, get_db
from app.application.services.project_service import (
    create_project,
    delete_project,
    get_project_or_404,
    list_projects,
    update_project,
)
from app.domain.models import User
from app.schemas.project import ProjectCreate, ProjectResponse, ProjectUpdate

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create(
    payload: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProjectResponse:
    project = create_project(db, current_user.organization_id, current_user.id, payload)
    return project


@router.get("", response_model=list[ProjectResponse])
def list_all(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
) -> list[ProjectResponse]:
    return list_projects(db, current_user.organization_id)


@router.get("/{project_id}", response_model=ProjectResponse)
def get_one(
    project_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProjectResponse:
    return get_project_or_404(db, current_user.organization_id, project_id)


@router.patch("/{project_id}", response_model=ProjectResponse)
def update(
    project_id: uuid.UUID,
    payload: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProjectResponse:
    project = get_project_or_404(db, current_user.organization_id, project_id)
    return update_project(db, project, payload)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete(
    project_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    project = get_project_or_404(db, current_user.organization_id, project_id)
    delete_project(db, project)
