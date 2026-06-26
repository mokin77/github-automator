"""FastAPI dependencies: get_current_user and role guard."""

from collections.abc import Callable

from fastapi import Depends, Header, HTTPException, Request, status
from sqlmodel import Session, select

from app.database import get_session
from app.users.models import User, UserRole


def get_current_user(
	request: Request,
	session: Session = Depends(get_session),
	x_user_id: int | None = Header(default=None, alias="X-User-Id"),
) -> User:
	"""Resolve authenticated user from request context.

	Prefers signed session cookie, with header fallback for local bootstrap/tests.
	"""
	session_user_id = request.session.get("user_id")
	resolved_user_id: int | None
	if isinstance(session_user_id, int):
		resolved_user_id = session_user_id
	else:
		resolved_user_id = x_user_id

	if resolved_user_id is None:
		raise HTTPException(
			status_code=status.HTTP_401_UNAUTHORIZED,
			detail="Missing authentication context.",
		)

	user = session.get(User, resolved_user_id)
	if user is None:
		raise HTTPException(
			status_code=status.HTTP_401_UNAUTHORIZED,
			detail="Unknown user.",
		)
	return user


def get_github_token(request: Request) -> str | None:
	"""Return OAuth token from signed session cookie when available."""
	token = request.session.get("github_access_token")
	if isinstance(token, str) and token:
		return token
	return None


def require_roles(*allowed_roles: UserRole) -> Callable[[User], User]:
	"""Return a dependency that enforces one of the allowed roles."""

	def _role_dependency(current_user: User = Depends(get_current_user)) -> User:
		if current_user.role not in allowed_roles:
			raise HTTPException(
				status_code=status.HTTP_403_FORBIDDEN,
				detail="Insufficient role for this operation.",
			)
		return current_user

	return _role_dependency


def ensure_seed_admin(session: Session) -> User:
	"""Create a default admin user in a fresh local database."""
	statement = select(User).where(User.role == UserRole.ADMIN)
	admin = session.exec(statement).first()
	if admin is not None:
		return admin

	admin = User(
		github_id=1,
		github_username="local-admin",
		email="admin@example.edu",
		role=UserRole.ADMIN,
	)
	session.add(admin)
	session.commit()
	session.refresh(admin)
	return admin
