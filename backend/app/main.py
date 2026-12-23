from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.core.rate_limit import RateLimitMiddleware
from app.models import *  # noqa: F401, F403
from app.routers import admin, ai, auth, automation, booking, client, crm, employee, payments, public
from app.seed import seed_database

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Path(settings.LOCAL_UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="AIVORYX AI STUDIO API",
    description="Production-oriented AI marketing, CRM, automation, scheduling, and billing API for AIVORYX AI STUDIO.",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RateLimitMiddleware)

Path(settings.LOCAL_UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.LOCAL_UPLOAD_DIR), name="uploads")

prefix = settings.API_V1_PREFIX
app.include_router(public.router, prefix=prefix)
app.include_router(auth.router, prefix=prefix)
app.include_router(admin.router, prefix=prefix)
app.include_router(client.router, prefix=prefix)
app.include_router(employee.router, prefix=prefix)
app.include_router(ai.router, prefix=prefix)
app.include_router(crm.router, prefix=prefix)
app.include_router(automation.router, prefix=prefix)
app.include_router(booking.router, prefix=prefix)
app.include_router(payments.router, prefix=prefix)


@app.get("/")
def root():
    return {
        "service": settings.APP_NAME,
        "tagline": "Automate Smarter. Market Better. Grow Faster.",
        "version": "1.0.0",
        "docs": "/docs",
    }


@app.get("/health")
@app.get(f"{prefix}/health")
def health_check():
    db_ok = False
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            db_ok = True
    except Exception:
        db_ok = False
    return {
        "status": "healthy" if db_ok else "degraded",
        "database_connected": db_ok,
        "database_engine": "postgresql" if settings.is_postgres else "sqlite",
        "environment": settings.APP_ENV,
    }
