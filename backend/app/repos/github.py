"""All GitHub API calls via httpx. Isolated here for easy mocking in tests."""

from datetime import datetime

import httpx

from app.repos.schemas import RepoSummary


def _parse_datetime(value: str | None) -> datetime | None:
	if value is None:
		return None
	return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _repo_from_github_payload(payload: dict[str, object]) -> RepoSummary:
	template_payload = payload.get("template_repository")
	template_name: str | None = None
	if isinstance(template_payload, dict):
		template_name_value = template_payload.get("name")
		if isinstance(template_name_value, str):
			template_name = template_name_value

	topics: list[str] = []
	topics_value = payload.get("topics")
	if isinstance(topics_value, list):
		topics = [topic for topic in topics_value if isinstance(topic, str)]

	name_value = payload.get("name")
	if not isinstance(name_value, str):
		raise RuntimeError("GitHub payload missing repo name.")

	created_at = _parse_datetime(payload.get("created_at") if isinstance(payload.get("created_at"), str) else None)
	if created_at is None:
		raise RuntimeError("GitHub payload missing created_at.")

	return RepoSummary(
		name=name_value,
		private=bool(payload.get("private", False)),
		archived=bool(payload.get("archived", False)),
		template=template_name,
		language=payload.get("language") if isinstance(payload.get("language"), str) else None,
		topics=topics,
		created_at=created_at,
		pushed_at=_parse_datetime(payload.get("pushed_at") if isinstance(payload.get("pushed_at"), str) else None),
	)


def _headers(token: str) -> dict[str, str]:
	return {
		"Authorization": f"Bearer {token}",
		"Accept": "application/vnd.github+json",
		"X-GitHub-Api-Version": "2022-11-28",
	}


def list_org_repos(org: str, token: str) -> list[RepoSummary]:
	"""Fetch all repositories for a GitHub organisation."""
	repos: list[RepoSummary] = []
	page = 1
	with httpx.Client(timeout=30.0) as client:
		while True:
			response = client.get(
				f"https://api.github.com/orgs/{org}/repos",
				headers=_headers(token),
				params={"type": "all", "per_page": 100, "page": page},
			)
			response.raise_for_status()
			payload = response.json()
			if not isinstance(payload, list):
				raise RuntimeError("Unexpected GitHub org repo response payload.")

			if len(payload) == 0:
				break

			repos.extend(_repo_from_github_payload(item) for item in payload if isinstance(item, dict))
			if len(payload) < 100:
				break
			page += 1

	return repos


def get_org_repo(org: str, repo_name: str, token: str) -> RepoSummary:
	"""Fetch a single repository in the configured organisation."""
	with httpx.Client(timeout=30.0) as client:
		response = client.get(
			f"https://api.github.com/repos/{org}/{repo_name}",
			headers=_headers(token),
		)
		response.raise_for_status()
		payload = response.json()
		if not isinstance(payload, dict):
			raise RuntimeError("Unexpected GitHub repo payload.")
		return _repo_from_github_payload(payload)


def patch_repo(
	org: str,
	repo_name: str,
	token: str,
	*,
	private: bool | None = None,
	archived: bool | None = None,
) -> None:
	"""Update repository properties through PATCH /repos/{org}/{repo}."""
	body: dict[str, object] = {}
	if private is not None:
		body["private"] = private
	if archived is not None:
		body["archived"] = archived
	if not body:
		return

	with httpx.Client(timeout=30.0) as client:
		response = client.patch(
			f"https://api.github.com/repos/{org}/{repo_name}",
			headers=_headers(token),
			json=body,
		)
		response.raise_for_status()


def replace_topics(org: str, repo_name: str, token: str, topics: list[str]) -> None:
	"""Replace repository topics through PUT /repos/{org}/{repo}/topics."""
	with httpx.Client(timeout=30.0) as client:
		response = client.put(
			f"https://api.github.com/repos/{org}/{repo_name}/topics",
			headers=_headers(token),
			json={"names": topics},
		)
		response.raise_for_status()


def create_repo(
	org: str,
	repo_name: str,
	token: str,
	*,
	private: bool = True,
	template_repo: str | None = None,
	description: str | None = None,
) -> dict[str, object]:
	"""Create a new repository in the organisation.
	
	Args:
		org: Organisation name
		repo_name: Name for the new repository
		token: GitHub OAuth token
		private: Whether the repo should be private (default: True)
		template_repo: Name of template repository to use (e.g., "my-org/my-template")
		description: Repository description
	
	Returns:
		Full repository payload from GitHub API
	
	API: POST /orgs/{org}/repos
	Requires scope: repo
	"""
	body: dict[str, object] = {
		"name": repo_name,
		"private": private,
	}
	if template_repo:
		body["template"] = True
		# template_repo format: "owner/repo-name" or just "repo-name" for same org
		if "/" not in template_repo:
			body["template_repository"] = f"{org}/{template_repo}"
		else:
			body["template_repository"] = template_repo
	if description:
		body["description"] = description

	with httpx.Client(timeout=30.0) as client:
		response = client.post(
			f"https://api.github.com/orgs/{org}/repos",
			headers=_headers(token),
			json=body,
		)
		response.raise_for_status()
		payload = response.json()
		if not isinstance(payload, dict):
			raise RuntimeError("Unexpected GitHub create repo response payload.")
		return payload


def check_user_exists(username: str, token: str | None = None) -> bool:
	"""Check if a GitHub user exists.
	
	Args:
		username: GitHub username to check
		token: Optional GitHub OAuth token (not required for public user lookup)
	
	Returns:
		True if user exists, False otherwise
	
	API: GET /users/{username}
	Requires scope: none (public endpoint)
	"""
	headers = _headers(token) if token else {"Accept": "application/vnd.github+json"}

	with httpx.Client(timeout=30.0) as client:
		response = client.get(
			f"https://api.github.com/users/{username}",
			headers=headers,
		)
		# 200 = exists, 404 = not found
		return response.status_code == 200


def add_collaborator(
	org: str,
	repo_name: str,
	username: str,
	token: str,
	permission: str = "write",
) -> bool:
	"""Add or update a collaborator on a repository.
	
	If the user is not already a collaborator, they will be invited.
	If they are already a collaborator, their permission will be updated.
	
	Args:
		org: Organisation name
		repo_name: Repository name
		username: GitHub username to add as collaborator
		token: GitHub OAuth token
		permission: Permission level - "read", "write", "maintain", "admin", or "triage"
	
	Returns:
		True if successful (201 created or 204 updated), False otherwise
	
	API: PUT /repos/{org}/{repo}/collaborators/{username}
	Requires scope: repo (for org repos)
	"""
	valid_permissions = {"read", "write", "maintain", "admin", "triage"}
	if permission not in valid_permissions:
		raise ValueError(f"Invalid permission '{permission}'. Must be one of: {valid_permissions}")

	with httpx.Client(timeout=30.0) as client:
		response = client.put(
			f"https://api.github.com/repos/{org}/{repo_name}/collaborators/{username}",
			headers=_headers(token),
			json={"permission": permission},
		)
		# 201 = created/invited, 204 = already collaborator (permission updated)
		return response.status_code in (201, 204)


def get_collaborator_permission(
	org: str,
	repo_name: str,
	username: str,
	token: str,
) -> str | None:
	"""Get the current permission level of a collaborator on a repository.
	
	Args:
		org: Organisation name
		repo_name: Repository name
		username: GitHub username
		token: GitHub OAuth token
	
	Returns:
		Permission level ("read", "write", "maintain", "admin", "triage") or None if not a collaborator
	
	API: GET /repos/{org}/{repo}/collaborators/{username}/permission
	Requires scope: repo (for org repos)
	"""
	with httpx.Client(timeout=30.0) as client:
		response = client.get(
			f"https://api.github.com/repos/{org}/{repo_name}/collaborators/{username}/permission",
			headers=_headers(token),
		)
		if response.status_code == 200:
			payload = response.json()
			if isinstance(payload, dict):
				return payload.get("permission")
		# 404 = not a collaborator
		return None
