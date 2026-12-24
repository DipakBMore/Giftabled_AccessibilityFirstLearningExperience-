from fastapi import APIRouter

from backend.app.api.v1 import (
    accessibility,
    activities,
    auth,
    conversations,
    notebooks,
    sources,
    submissions,
    users,
)

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(accessibility.router)
api_router.include_router(notebooks.router)
api_router.include_router(sources.router)
api_router.include_router(conversations.router)
api_router.include_router(activities.router)
api_router.include_router(submissions.router)
