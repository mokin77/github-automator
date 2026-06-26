"""SQLModel engine setup and session dependency for FastAPI."""

from collections.abc import Generator

from sqlmodel import Session, SQLModel, create_engine

from app.config import settings


engine = create_engine(
	settings.database_url,
	echo=settings.debug,
	pool_pre_ping=True,
)


def create_db_and_tables() -> None:
	"""Create database tables at startup for MVP bootstrapping."""
	SQLModel.metadata.create_all(engine)


def get_session() -> Generator[Session, None, None]:
	"""Yield a request-scoped SQLModel session."""
	with Session(engine) as session:
		yield session
