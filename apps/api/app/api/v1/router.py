from fastapi import APIRouter

api_router = APIRouter()

# Sub-routers (auth, projects, datasets, ai, quantum, ...) are registered here
# as each module is implemented — see PROJECT_STATUS.md for current coverage.
