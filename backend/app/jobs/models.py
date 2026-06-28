"""SQLModel DB table definitions for job tracking."""

from datetime import datetime, timezone
from enum import StrEnum
from typing import Any

from sqlalchemy import JSON
from sqlmodel import Field, SQLModel


class JobStatus(StrEnum):
    """Status of a repo creation job."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    PENDING_RETRY = "pending_retry"


class RepoConfigDB:
    """Stored repo configuration for retry fallback."""

    def __init__(
        self,
        repo_name: str,
        template: str | None = None,
        private: bool = True,
        collaborators: list[dict[str, str]] = [],
    ):
        self.repo_name = repo_name
        self.template = template
        self.private = private
        self.collaborators = collaborators or []


class CollaboratorAssignment:
    """Result of a collaborator assignment attempt."""

    def __init__(
        self,
        repo_name: str,
        username: str,
        permission: str,
        status: str,
        error_message: str | None = None,
    ):
        self.repo_name = repo_name
        self.username = username
        self.permission = permission
        self.status = status
        self.error_message = error_message


class RepoCreationJob(SQLModel, table=True):
    """Tracks async repo creation + collaborator assignment jobs."""

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    status: JobStatus = Field(default=JobStatus.PENDING, index=True)
    # Input data (stored for retry fallback)
    repos: list[dict[str, Any]] = Field(
        default_factory=list, sa_type=JSON
    )  # JSON: list of repo configs
    webhook_url: str | None = None
    # Results
    created_repos: list[dict[str, Any]] = Field(
        default_factory=list, sa_type=JSON
    )  # [{"name": str, "url": str, "status": str}]
    failed_repos: list[dict[str, Any]] = Field(
        default_factory=list, sa_type=JSON
    )  # [{"name": str, "error": str}]
    collaborator_assignments: list[dict[str, Any]] = Field(
        default_factory=list, sa_type=JSON
    )  # JSON
    # Timestamps
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error_message: str | None = None
    retry_count: int = Field(default=0)
