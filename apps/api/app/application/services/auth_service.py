import re
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import create_token, hash_password, verify_password
from app.domain.models import Organization, User
from app.domain.models.enums import UserRole
from app.schemas.auth import RegisterRequest, TokenResponse


class EmailAlreadyRegisteredError(Exception):
    pass


class InvalidCredentialsError(Exception):
    pass


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")
    return slug or "org"


def _unique_slug(db: Session, base_slug: str) -> str:
    slug = base_slug
    suffix = 1
    while db.execute(select(Organization).where(Organization.slug == slug)).scalar_one_or_none():
        suffix += 1
        slug = f"{base_slug}-{suffix}"
    return slug


def register_user(db: Session, payload: RegisterRequest) -> User:
    existing = db.execute(select(User).where(User.email == payload.email)).scalar_one_or_none()
    if existing is not None:
        raise EmailAlreadyRegisteredError(payload.email)

    organization = Organization(
        name=payload.organization_name,
        slug=_unique_slug(db, _slugify(payload.organization_name)),
    )
    db.add(organization)
    db.flush()

    user = User(
        organization_id=organization.id,
        email=payload.email,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
        role=UserRole.ADMINISTRATOR,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> User:
    user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if user is None or not user.is_active or not verify_password(password, user.hashed_password):
        raise InvalidCredentialsError()
    return user


def issue_token_pair(user: User) -> TokenResponse:
    subject = str(user.id)
    return TokenResponse(
        access_token=create_token(subject, "access", {"role": user.role.value}),
        refresh_token=create_token(subject, "refresh"),
    )


def get_user_by_id(db: Session, user_id: str | uuid.UUID) -> User | None:
    return db.get(User, user_id)
