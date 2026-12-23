from fastapi import FastAPI
from backend.database import Base, engine
from backend.routers import auth, learning

Base.metadata.create_all(engine)
app = FastAPI(title="LearnAble API")
app.include_router(auth.router)
app.include_router(learning.router)
