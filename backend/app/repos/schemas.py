"""Pydantic request/response schemas for repo endpoints."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field


class RepoSummary(BaseModel):
	name: str
	private: bool
	archived: bool
	template: str | None = None
	language: str | None = None
	topics: list[str] = Field(default_factory=list)
	created_at: datetime
	pushed_at: datetime | None = None


class RepoListResponse(BaseModel):
	total: int
	items: list[RepoSummary]


class RepoFilterParams(BaseModel):
	name: str | None = None
	template: str | None = None
	language: str | None = None
	topic: str | None = None
	created_from: date | None = None
	created_to: date | None = None


BulkActionType = Literal[
	"archive",
	"unarchive",
	"set_visibility",
	"add_topic",
	"remove_topic",
]


class BulkPreviewRequest(BaseModel):
	repo_names: list[str] = Field(min_length=1)
	action: BulkActionType
	visibility: Literal["public", "private"] | None = None
	topic: str | None = None


class BulkPreviewItem(BaseModel):
	repo_name: str
	before: dict[str, object]
	after: dict[str, object]
	will_change: bool
	risk_flags: list[str] = Field(default_factory=list)
	skipped_reason: str | None = None
	active_recently: bool = False


class BulkPreviewResponse(BaseModel):
	matched_count: int
	change_count: int
	skipped_count: int
	contains_recent_activity: bool
	items: list[BulkPreviewItem]


class BulkExecuteRequest(BulkPreviewRequest):
	force_recent_activity: bool = False


class BulkExecuteResponse(BaseModel):
	executed_count: int
	skipped_count: int
	items: list[BulkPreviewItem]


# Repo Creation Schemas
class CollaboratorConfig(BaseModel):
	"""Configuration for a single collaborator."""

	username: str = Field(..., description="GitHub username")
	permission: Literal["read", "write", "maintain", "admin", "triage"] = Field(
		default="write", description="Permission level"
	)


class RepoConfig(BaseModel):
	"""Configuration for creating a single repository."""

	repo_name: str = Field(..., description="Repository name (e.g., SEB-26-G01)")
	template: str | None = Field(default=None, description="Template repository name")
	private: bool = Field(default=True, description="Whether repo should be private")
	collaborators: list[CollaboratorConfig] = Field(
		default_factory=list, description="List of collaborators to invite"
	)


# Direct Collaborator Assignment Schemas
class CollaboratorAssignRequest(BaseModel):
	"""Request to assign collaborators to a repository."""

	collaborators: list[CollaboratorConfig] = Field(
		..., min_length=1, description="List of collaborators to assign"
	)


class CollaboratorResult(BaseModel):
	"""Result of a single collaborator assignment."""

	username: str
	permission: str
	status: Literal["success", "failed", "skipped"]
	error_message: str | None = None


class CollaboratorAssignResponse(BaseModel):
	"""Response for collaborator assignment."""

	repo_name: str
	assigned: list[CollaboratorResult]
	failed: list[CollaboratorResult] = Field(default_factory=list)
