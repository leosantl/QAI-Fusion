from fastapi import APIRouter

from app.api.v1.routes import ai, auth, datasets, projects, quantum

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(projects.router)
api_router.include_router(datasets.router)
api_router.include_router(ai.router)
api_router.include_router(quantum.router)

# Further sub-routers (qml, optimization, hybrid, ...) are registered
# here as each module is implemented — see PROJECT_STATUS.md.
