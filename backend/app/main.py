from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from backend.app.api.v1 import api_router
from backend.app.core.config import settings
from backend.app.database.base import Base
from backend.app.database.connection import engine
from backend.app.database.session import SessionLocal
from backend.app.services.accessibility_catalog import seed_accessibility_features


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine, checkfirst=True)
    with SessionLocal() as db:
        seed_accessibility_features(db)
    yield


app = FastAPI(title="LearnAble API", version="1.0.0", lifespan=lifespan)

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


app.include_router(api_router)
