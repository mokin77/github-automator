"""FastAPI app initialization, router registration, and startup hooks."""

from contextlib import asynccontextmanager

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session
from starlette.middleware.sessions import SessionMiddleware

from app.auth.dependencies import ensure_seed_admin
from app.auth.router import router as auth_router
from app.config import settings
from app.database import create_db_and_tables, engine
from app.jobs.router import router as jobs_router
from app.repos.router import router as repos_router
from app.scheduler.jobs import setup_scheduler
from app.users.router import router as users_router


# Global scheduler instance
scheduler: BackgroundScheduler | None = None


@asynccontextmanager
async def lifespan(_: FastAPI):
	"""Initialize persistent resources before serving requests."""
	global scheduler
	
	# Initialize database
	create_db_and_tables()
	
	# Ensure seed admin exists
	with Session(engine) as session:
		ensure_seed_admin(session)
	
	# Initialize and configure scheduler
	scheduler = BackgroundScheduler()
	setup_scheduler(scheduler)
	scheduler.start()
	
	yield
	
	# Shutdown scheduler
	if scheduler:
		scheduler.shutdown()


app = FastAPI(
	title=settings.app_name,
	debug=settings.debug,
	version="0.1.0",
	lifespan=lifespan,
)

app.add_middleware(
	SessionMiddleware,
	secret_key=settings.session_secret_key,
	same_site="lax",
	https_only=False,
)

app.add_middleware(
	CORSMiddleware,
	allow_origins=[settings.frontend_origin],
	allow_credentials=True,
	allow_methods=["*"],
	allow_headers=["*"],
)


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
	"""Simple liveness endpoint."""
	return {"status": "ok", "env": settings.app_env}


app.include_router(auth_router, prefix="/api")
app.include_router(repos_router, prefix="/api")
app.include_router(users_router, prefix="/api")
app.include_router(jobs_router, prefix="/api")
