"""Pydantic request/response schemas for job endpoints."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.repos.schemas import CollaboratorConfig, RepoConfig


class JobCreateRequest(BaseModel):
	"""Request to create repos with optional collaborator assignment."""

	repos: list[RepoConfig] = Field(
		..., min_length=1, description="List of repository configurations"
	)
	webhook_url: str | None = Field(
		default=None, description="URL to POST webhook notification when job completes"
	)


class JobCreateResponse(BaseModel):
	"""Response for job creation."""

	job_id: int
	status: Literal["pending"]
	message: str


class JobSummary(BaseModel):
	"""Summary of a job for list responses."""

	id: int
	user_id: int
	status: str
	repo_count: int
	collaborator_count: int
	created_at: datetime
	completed_at: datetime | None = None


class JobListParams(BaseModel):
	"""Query parameters for listing jobs."""

	status: str | None = Field(default=None, description="Filter by status")
	user_id: int | None = Field(default=None, description="Filter by user ID")
	limit: int = Field(default=100, ge=1, le=500)
	offset: int = Field(default=0, ge=0)


class JobListResponse(BaseModel):
	"""Response for listing jobs."""

	total: int
	items: list[JobSummary]


class JobDetailResponse(BaseModel):
	"""Full detail of a job."""

	id: int
	user_id: int
	status: str
	webhook_url: str | None = None
	# Input
	repos: list[RepoConfig]
	# Results
	created_repos: list[dict[str, str]]
	failed_repos: list[dict[str, str]]
	collaborator_assignments: list[dict[str, str | None]]
	# Timestamps
	created_at: datetime
	started_at: datetime | None = None
	completed_at: datetime | None = None
	error_message: str | None = None
	retry_count: int


class WebhookPayload(BaseModel):
	"""Payload sent to webhook URL on job completion."""

	event: Literal["job.completed", "job.failed"]
	job_id: int
	status: str
	timestamp: str
	summary: dict[str, int] = Field(
		..., description="Summary with repos_created, repos_failed, collaborators_assigned, collaborators_failed"
	)


class JobRetryResponse(BaseModel):
	"""Response for job retry."""

	success: bool
	message: str
	job_id: int


class JobStatusResponse(BaseModel):
	"""Response for job status check."""

	job_id: int
	status: str
	progress: dict[str, int] | None = None
	message: str | None = None
