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
