from fastapi import APIRouter

from app.api.v1.routes import auth, datasets, projects

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(projects.router)
api_router.include_router(datasets.router)

# Further sub-routers (ai, quantum, qml, optimization, hybrid, ...) are
# registered here as each module is implemented — see PROJECT_STATUS.md.
