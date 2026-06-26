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
