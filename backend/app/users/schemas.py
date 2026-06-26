"""Pydantic request/response schemas for user endpoints."""

from pydantic import BaseModel

from app.users.models import UserRole


class UserSummary(BaseModel):
	id: int
	github_username: str
	email: str
	role: UserRole


class UpdateUserRoleRequest(BaseModel):
	role: UserRole
