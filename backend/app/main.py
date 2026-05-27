from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.core.config import get_settings

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: run DB migrations, seed default user
    from app.core.database import init_db
    await init_db()
    yield
    # Shutdown: cleanup if needed


app = FastAPI(
    title="AutoApply Jobs API",
    description="AI-powered job search, matching, and cold email tool",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    return {"status": "ok"}


# Routers are registered after DB models are imported
from app.api import resume, jobs, coldmail  # noqa: E402

app.include_router(resume.router, prefix="/resume", tags=["resume"])
app.include_router(jobs.router, prefix="/jobs", tags=["jobs"])
app.include_router(coldmail.router, prefix="/coldmail", tags=["coldmail"])
