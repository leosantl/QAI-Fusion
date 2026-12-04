from fastapi import APIRouter

from app.api.v1.routes import ai, auth, datasets, hybrid, optimization, projects, qml, quantum

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(projects.router)
api_router.include_router(datasets.router)
api_router.include_router(ai.router)
api_router.include_router(quantum.router)
api_router.include_router(qml.router)
api_router.include_router(optimization.router)
api_router.include_router(hybrid.router)
