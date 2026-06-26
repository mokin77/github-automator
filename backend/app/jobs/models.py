"""SQLModel DB table definitions for job tracking."""

from datetime import datetime, timezone
from enum import StrEnum

from sqlmodel import Field, SQLModel


class JobStatus(StrEnum):
	"""Status of a repo creation job."""

	PENDING = "pending"
	PROCESSING = "processing"
	COMPLETED = "completed"
	FAILED = "failed"
	PENDING_RETRY = "pending_retry"


class RepoConfigDB(SQLModel, table=False):
	"""Stored repo configuration for retry fallback."""

	repo_name: str
	template: str | None = None
	private: bool = True
	collaborators: list[dict[str, str]] = Field(default_factory=list)  # [{"username": str, "permission": str}]


class CollaboratorAssignment(SQLModel, table=False):
	"""Result of a collaborator assignment attempt."""

	repo_name: str
	username: str
	permission: str  # "write" or "maintain"
	status: str  # "pending", "success", "failed"
	error_message: str | None = None


class RepoCreationJob(SQLModel, table=True):
	"""Tracks async repo creation + collaborator assignment jobs."""

	id: int | None = Field(default=None, primary_key=True)
	user_id: int = Field(index=True)
	status: JobStatus = Field(default=JobStatus.PENDING, index=True)
	# Input data (stored for retry fallback)
	repos: list[RepoConfigDB] = Field(default_factory=list, sa_type=list)  # JSON: list of repo configs
	webhook_url: str | None = None
	# Results
	created_repos: list[dict[str, str]] = Field(default_factory=list)  # [{"name": str, "url": str, "status": str}]
	failed_repos: list[dict[str, str]] = Field(default_factory=list)  # [{"name": str, "error": str}]
	collaborator_assignments: list[CollaboratorAssignment] = Field(default_factory=list)  # JSON
	# Timestamps
	created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
	started_at: datetime | None = None
	completed_at: datetime | None = None
	error_message: str | None = None
	retry_count: int = Field(default=0)
