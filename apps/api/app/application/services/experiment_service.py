from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.models import Experiment, Project


def get_or_create_experiment(
    db: Session,
    project: Project,
    name: str,
    *,
    code: str | None = None,
    scientific_question: str | None = None,
    objective: str | None = None,
) -> Experiment:
    stmt = select(Experiment).where(Experiment.project_id == project.id, Experiment.name == name)
    experiment = db.execute(stmt).scalar_one_or_none()
    if experiment is None:
        experiment = Experiment(
            project_id=project.id,
            name=name,
            code=code,
            scientific_question=scientific_question,
            objective=objective,
        )
        db.add(experiment)
        db.flush()
    return experiment
