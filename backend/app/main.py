from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import compare, schedules, systems
from app.config import get_settings
from app.db import Base, engine
from app import models  # noqa: F401  (garante registro das tabelas)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    if settings.use_mock:
        from app.db import SessionLocal
        from app.services.mock import seed_systems

        db = SessionLocal()
        try:
            seed_systems(db)
        finally:
            db.close()
    yield


app = FastAPI(title="GitHub Release Dashboard", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(systems.router)
app.include_router(schedules.router)
app.include_router(compare.router)


@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok"}
