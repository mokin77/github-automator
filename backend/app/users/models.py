"""SQLModel DB table definition: User."""

from datetime import datetime, timezone
from enum import StrEnum

from sqlmodel import Field, SQLModel


class UserRole(StrEnum):
	"""Authorisation roles supported by the application."""

	ADMIN = "admin"
	TEACHER = "teacher"
	READONLY = "readonly"


class User(SQLModel, table=True):
	"""Persisted user profile mapped from GitHub OAuth identity."""

	id: int | None = Field(default=None, primary_key=True)
	github_id: int = Field(index=True, unique=True)
	github_username: str = Field(index=True)
	email: str
	role: UserRole = Field(default=UserRole.READONLY, index=True)
	created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
	last_login_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
