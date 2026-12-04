import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.models import Project
from app.schemas.project import ProjectCreate, ProjectUpdate


def create_project(
    db: Session, organization_id: uuid.UUID, owner_id: uuid.UUID, payload: ProjectCreate
) -> Project:
    project = Project(
        organization_id=organization_id,
        owner_id=owner_id,
        name=payload.name,
        description=payload.description,
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


def list_projects(db: Session, organization_id: uuid.UUID) -> list[Project]:
    stmt = select(Project).where(Project.organization_id == organization_id).order_by(Project.created_at.desc())
    return list(db.execute(stmt).scalars().all())


def get_project_or_404(db: Session, organization_id: uuid.UUID, project_id: uuid.UUID) -> Project:
    project = db.get(Project, project_id)
    if project is None or project.organization_id != organization_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Projeto não encontrado")
    return project


def update_project(db: Session, project: Project, payload: ProjectUpdate) -> Project:
    if payload.name is not None:
        project.name = payload.name
    if payload.description is not None:
        project.description = payload.description
    db.commit()
    db.refresh(project)
    return project


def delete_project(db: Session, project: Project) -> None:
    db.delete(project)
    db.commit()
