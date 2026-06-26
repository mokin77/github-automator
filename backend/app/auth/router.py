"""Auth router endpoints."""

import secrets
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlmodel import Session, select
from starlette.responses import RedirectResponse

from app.auth.dependencies import ensure_seed_admin, get_current_user
from app.config import settings
from app.database import get_session
from app.users.models import User, UserRole

router = APIRouter(prefix="/auth", tags=["auth"])


class CurrentUserResponse(BaseModel):
	id: int
	github_username: str
	email: str
	role: UserRole


class BootstrapResponse(BaseModel):
	user_id: int
	role: UserRole
	note: str


def _resolve_role(username: str) -> UserRole:
	admin_usernames = {name.strip() for name in settings.admin_usernames.split(",") if name.strip()}
	if username in admin_usernames:
		return UserRole.ADMIN
	return UserRole.TEACHER


@router.get("/me", response_model=CurrentUserResponse)
def me(current_user: User = Depends(get_current_user)) -> CurrentUserResponse:
	"""Return the authenticated user profile."""
	return CurrentUserResponse(
		id=current_user.id or 0,
		github_username=current_user.github_username,
		email=current_user.email,
		role=current_user.role,
	)


@router.post("/bootstrap", response_model=BootstrapResponse)
def bootstrap_auth_for_local_dev(session: Session = Depends(get_session)) -> BootstrapResponse:
	"""Create and return a default admin user for local development.

	This endpoint is disabled outside the dev environment.
	"""
	if settings.app_env != "dev":
		raise HTTPException(
			status_code=status.HTTP_403_FORBIDDEN,
			detail="Bootstrap is only available in dev environment.",
		)

	admin = ensure_seed_admin(session)
	return BootstrapResponse(
		user_id=admin.id or 0,
		role=admin.role,
		note="Use this value as X-User-Id request header.",
	)


@router.get("/github")
def github_login(request: Request) -> RedirectResponse:
	"""Start GitHub OAuth login flow."""
	if not settings.github_client_id or not settings.github_client_secret or not settings.github_org:
		raise HTTPException(
			status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
			detail="GitHub OAuth is not configured. Set client id/secret and org.",
		)

	state = secrets.token_urlsafe(24)
	request.session["oauth_state"] = state

	redirect_uri = settings.github_oauth_redirect_uri or str(request.url_for("github_callback"))
	params = urlencode(
		{
			"client_id": settings.github_client_id,
			"redirect_uri": redirect_uri,
			"scope": settings.github_oauth_scopes,
			"state": state,
		}
	)
	return RedirectResponse(url=f"https://github.com/login/oauth/authorize?{params}")


@router.get("/github/callback", name="github_callback")
def github_callback(
	request: Request,
	code: str,
	state: str,
	session: Session = Depends(get_session),
) -> RedirectResponse:
	"""Handle GitHub OAuth callback and persist signed session."""
	expected_state = request.session.get("oauth_state")
	if not expected_state or state != expected_state:
		raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid OAuth state.")

	if not settings.github_client_id or not settings.github_client_secret or not settings.github_org:
		raise HTTPException(
			status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
			detail="GitHub OAuth is not configured.",
		)

	redirect_uri = settings.github_oauth_redirect_uri or str(request.url_for("github_callback"))
	with httpx.Client(timeout=20.0) as client:
		token_response = client.post(
			"https://github.com/login/oauth/access_token",
			headers={"Accept": "application/json"},
			data={
				"client_id": settings.github_client_id,
				"client_secret": settings.github_client_secret,
				"code": code,
				"redirect_uri": redirect_uri,
				"state": state,
			},
		)
		token_response.raise_for_status()
		token_payload = token_response.json()
		access_token = token_payload.get("access_token")
		if not isinstance(access_token, str) or not access_token:
			raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="OAuth token exchange failed.")

		user_response = client.get(
			"https://api.github.com/user",
			headers={
				"Authorization": f"Bearer {access_token}",
				"Accept": "application/vnd.github+json",
			},
		)
		user_response.raise_for_status()
		github_user = user_response.json()

		membership_response = client.get(
			f"https://api.github.com/user/memberships/orgs/{settings.github_org}",
			headers={
				"Authorization": f"Bearer {access_token}",
				"Accept": "application/vnd.github+json",
			},
		)

	if membership_response.status_code == status.HTTP_404_NOT_FOUND:
		raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User is not a member of the configured org.")
	if membership_response.status_code == status.HTTP_403_FORBIDDEN:
		raise HTTPException(
			status_code=status.HTTP_403_FORBIDDEN,
			detail=(
				"GitHub forbids the org membership check. Ensure the OAuth app is allowed for the org, "
				"and the user granted the required read:org scope."
			),
		)
	membership_response.raise_for_status()
	membership_payload = membership_response.json()
	if membership_payload.get("state") != "active":
		raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Org membership is not active.")

	github_id = github_user.get("id")
	github_username = github_user.get("login")
	email = github_user.get("email") or f"{github_username}@users.noreply.github.com"
	if not isinstance(github_id, int) or not isinstance(github_username, str):
		raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Unexpected GitHub user payload.")

	role = _resolve_role(github_username)
	user = session.exec(select(User).where(User.github_id == github_id)).first()
	if user is None:
		user = User(
			github_id=github_id,
			github_username=github_username,
			email=email,
			role=role,
		)
		session.add(user)
	else:
		user.github_username = github_username
		user.email = email
		user.role = role
		session.add(user)

	session.commit()
	session.refresh(user)

	request.session["user_id"] = user.id
	request.session["github_access_token"] = access_token
	request.session["github_username"] = github_username
	request.session.pop("oauth_state", None)

	return RedirectResponse(url=f"{settings.frontend_origin}/#/repos")


@router.post("/logout")
def logout(request: Request) -> dict[str, str]:
	"""Clear session cookie state."""
	request.session.clear()
	return {"status": "ok"}
