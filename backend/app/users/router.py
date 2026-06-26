"""User list and role management endpoints (admin only)."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.auth.dependencies import require_roles
from app.database import get_session
from app.users.models import User, UserRole
from app.users.schemas import UpdateUserRoleRequest, UserSummary

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=list[UserSummary])
def list_users(
	session: Session = Depends(get_session),
	_: User = Depends(require_roles(UserRole.ADMIN)),
) -> list[UserSummary]:
	"""List all known users."""
	users = session.exec(select(User).order_by(User.id)).all()
	return [
		UserSummary(
			id=user.id or 0,
			github_username=user.github_username,
			email=user.email,
			role=user.role,
		)
		for user in users
	]


@router.patch("/{user_id}", response_model=UserSummary)
def update_user_role(
	user_id: int,
	payload: UpdateUserRoleRequest,
	session: Session = Depends(get_session),
	_: User = Depends(require_roles(UserRole.ADMIN)),
) -> UserSummary:
	"""Update a single user's role."""
	user = session.get(User, user_id)
	if user is None:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

	user.role = payload.role
	session.add(user)
	session.commit()
	session.refresh(user)

	return UserSummary(
		id=user.id or 0,
		github_username=user.github_username,
		email=user.email,
		role=user.role,
	)
