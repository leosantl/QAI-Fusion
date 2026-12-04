from fastapi import APIRouter

from app.api.v1.routes import auth

api_router = APIRouter()
api_router.include_router(auth.router)

# Further sub-routers (projects, datasets, ai, quantum, ...) are registered
# here as each module is implemented — see PROJECT_STATUS.md for coverage.
