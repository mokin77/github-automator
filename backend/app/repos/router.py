"""Repo endpoints: list and read-only detail for MVP foundation."""

from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.auth.dependencies import get_current_user, get_github_token, require_roles
from app.config import settings
from app.repos.github import (
    add_collaborator,
    check_user_exists,
    get_collaborator_permission,
    get_org_repo,
    list_org_repos,
    patch_repo,
    replace_topics,
)
from app.repos.schemas import (
    BulkExecuteRequest,
    BulkExecuteResponse,
    BulkPreviewItem,
    BulkPreviewRequest,
    BulkPreviewResponse,
    CollaboratorAssignRequest,
    CollaboratorAssignResponse,
    CollaboratorResult,
    RepoListResponse,
    RepoSummary,
)
from app.users.models import User, UserRole

router = APIRouter(prefix="/repos", tags=["repos"])

# Temporary dataset while GitHub API integration is implemented.
_REPO_CACHE: list[RepoSummary] = [
    RepoSummary(
        name="SEB-26-G03",
        private=True,
        archived=False,
        template="seb-project-template",
        language="Python",
        topics=["seb", "2026", "group-project"],
        created_at=datetime(2026, 2, 18, 9, 0, tzinfo=timezone.utc),
        pushed_at=datetime(2026, 6, 14, 12, 30, tzinfo=timezone.utc),
    ),
    RepoSummary(
        name="teacher-demo-fastapi",
        private=False,
        archived=False,
        template=None,
        language="Python",
        topics=["teacher-example"],
        created_at=datetime(2025, 10, 1, 8, 15, tzinfo=timezone.utc),
        pushed_at=datetime(2026, 5, 20, 10, 0, tzinfo=timezone.utc),
    ),
    RepoSummary(
        name="legacy-archive-2024-g12",
        private=True,
        archived=True,
        template="seb-project-template",
        language="Java",
        topics=["archive", "2024", "group-project"],
        created_at=datetime(2024, 3, 4, 13, 0, tzinfo=timezone.utc),
        pushed_at=datetime(2024, 5, 2, 15, 0, tzinfo=timezone.utc),
    ),
]


def _get_repo_by_name(repo_name: str) -> RepoSummary | None:
    for repo in _REPO_CACHE:
        if repo.name == repo_name:
            return repo
    return None


def _repo_index(items: list[RepoSummary]) -> dict[str, RepoSummary]:
    return {repo.name: repo for repo in items}


async def _load_repos_for_request(token: str | None) -> list[RepoSummary]:
    if token and settings.github_org:
        try:
            return await list_org_repos(settings.github_org, token)
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to fetch repositories from GitHub: {exc}",
            ) from exc
    return _REPO_CACHE


def _is_active_recently(repo: RepoSummary) -> bool:
    if repo.pushed_at is None:
        return False
    return repo.pushed_at >= datetime.now(timezone.utc) - timedelta(days=14)


def _repo_state(repo: RepoSummary) -> dict[str, object]:
    return {
        "private": repo.private,
        "archived": repo.archived,
        "topics": list(repo.topics),
    }


def _simulate_action(
    repo: RepoSummary,
    payload: BulkPreviewRequest,
) -> tuple[dict[str, object], bool, str | None, list[str]]:
    after = _repo_state(repo)
    risk_flags: list[str] = []
    skipped_reason: str | None = None

    if payload.action == "archive":
        risk_flags.append("archive")
        if repo.archived:
            skipped_reason = "already_archived"
        else:
            after["archived"] = True

    elif payload.action == "unarchive":
        if not repo.archived:
            skipped_reason = "already_unarchived"
        else:
            after["archived"] = False

    elif payload.action == "set_visibility":
        risk_flags.append("visibility_change")
        if payload.visibility is None:
            skipped_reason = "missing_visibility"
        else:
            private = payload.visibility == "private"
            if repo.private == private:
                skipped_reason = "already_target_visibility"
            else:
                after["private"] = private

    elif payload.action == "add_topic":
        if not payload.topic:
            skipped_reason = "missing_topic"
        else:
            topics = list(repo.topics)
            if payload.topic in topics:
                skipped_reason = "topic_already_exists"
            else:
                topics.append(payload.topic)
                after["topics"] = topics

    elif payload.action == "remove_topic":
        if not payload.topic:
            skipped_reason = "missing_topic"
        else:
            topics = list(repo.topics)
            if payload.topic not in topics:
                skipped_reason = "topic_not_found"
            else:
                after["topics"] = [topic for topic in topics if topic != payload.topic]

    will_change = after != _repo_state(repo)
    return after, will_change, skipped_reason, risk_flags


def _build_preview(
    payload: BulkPreviewRequest,
    repo_lookup: dict[str, RepoSummary],
) -> BulkPreviewResponse:
    preview_items: list[BulkPreviewItem] = []
    contains_recent_activity = False

    for repo_name in payload.repo_names:
        repo = repo_lookup.get(repo_name)
        if repo is None:
            preview_items.append(
                BulkPreviewItem(
                    repo_name=repo_name,
                    before={},
                    after={},
                    will_change=False,
                    skipped_reason="repo_not_found",
                )
            )
            continue

        before = _repo_state(repo)
        after, will_change, skipped_reason, risk_flags = _simulate_action(repo, payload)
        active_recently = _is_active_recently(repo)

        if active_recently and payload.action in {"archive", "set_visibility"}:
            contains_recent_activity = True
            risk_flags = [*risk_flags, "recent_activity_14_days"]

        preview_items.append(
            BulkPreviewItem(
                repo_name=repo_name,
                before=before,
                after=after,
                will_change=will_change,
                risk_flags=risk_flags,
                skipped_reason=skipped_reason,
                active_recently=active_recently,
            )
        )

    change_count = len([item for item in preview_items if item.will_change])
    skipped_count = len([item for item in preview_items if not item.will_change])

    return BulkPreviewResponse(
        matched_count=len(payload.repo_names),
        change_count=change_count,
        skipped_count=skipped_count,
        contains_recent_activity=contains_recent_activity,
        items=preview_items,
    )


@router.get("", response_model=RepoListResponse)
async def list_repos(
    name: str | None = Query(default=None),
    template: str | None = Query(default=None),
    language: str | None = Query(default=None),
    topic: str | None = Query(default=None),
    created_from: date | None = Query(default=None),
    created_to: date | None = Query(default=None),
    github_token: str | None = Depends(get_github_token),
    _: User = Depends(get_current_user),
) -> RepoListResponse:
    """List repositories with server-side filters."""
    items = await _load_repos_for_request(github_token)

    if name:
        needle = name.lower().strip()
        items = [repo for repo in items if needle in repo.name.lower()]

    if template:
        template_needle = template.lower().strip()
        items = [
            repo for repo in items if (repo.template or "").lower() == template_needle
        ]

    if language:
        language_needle = language.lower().strip()
        items = [
            repo for repo in items if (repo.language or "").lower() == language_needle
        ]

    if topic:
        topic_needle = topic.lower().strip()
        items = [
            repo
            for repo in items
            if any(
                existing_topic.lower() == topic_needle for existing_topic in repo.topics
            )
        ]

    if created_from:
        items = [repo for repo in items if repo.created_at.date() >= created_from]

    if created_to:
        items = [repo for repo in items if repo.created_at.date() <= created_to]

    return RepoListResponse(total=len(items), items=items)


@router.get("/{repo_name}", response_model=RepoSummary)
async def get_repo(
    repo_name: str,
    github_token: str | None = Depends(get_github_token),
    _: User = Depends(get_current_user),
) -> RepoSummary:
    """Return a single repository by name."""
    if github_token and settings.github_org:
        try:
            return await get_org_repo(settings.github_org, repo_name, github_token)
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to fetch repository from GitHub: {exc}",
            ) from exc

    repo = _get_repo_by_name(repo_name)
    if repo is not None:
        return repo

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Repository '{repo_name}' was not found.",
    )


@router.post("/bulk/preview", response_model=BulkPreviewResponse)
async def bulk_preview(
    payload: BulkPreviewRequest,
    github_token: str | None = Depends(get_github_token),
    _: User = Depends(require_roles(UserRole.ADMIN, UserRole.TEACHER)),
) -> BulkPreviewResponse:
    """Return a dry-run summary of bulk action effects and risks."""
    repos = await _load_repos_for_request(github_token)
    return _build_preview(payload, _repo_index(repos))


@router.post("/bulk/execute", response_model=BulkExecuteResponse)
async def bulk_execute(
    payload: BulkExecuteRequest,
    github_token: str | None = Depends(get_github_token),
    _: User = Depends(require_roles(UserRole.ADMIN, UserRole.TEACHER)),
) -> BulkExecuteResponse:
    """Execute previously previewed bulk actions."""
    repos = await _load_repos_for_request(github_token)
    preview = _build_preview(payload, _repo_index(repos))

    if preview.contains_recent_activity and not payload.force_recent_activity:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Contains repositories active within the last 14 days. Confirm with force_recent_activity.",
        )

    executed_count = 0
    for item in preview.items:
        if not item.will_change:
            continue

        if github_token and settings.github_org:
            try:
                private_value = item.after.get("private")
                archived_value = item.after.get("archived")
                await patch_repo(
                    settings.github_org,
                    item.repo_name,
                    github_token,
                    private=private_value if isinstance(private_value, bool) else None,
                    archived=archived_value if isinstance(archived_value, bool) else None,
                )
                topics_value = item.after.get("topics")
                if isinstance(topics_value, list):
                    await replace_topics(
                        settings.github_org,
                        item.repo_name,
                        github_token,
                        [str(topic) for topic in topics_value],
                    )
            except Exception as exc:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail=f"Failed to execute GitHub bulk action: {exc}",
                ) from exc
        else:
            repo = _get_repo_by_name(item.repo_name)
            if repo is None:
                continue
            repo.private = bool(item.after.get("private", repo.private))
            repo.archived = bool(item.after.get("archived", repo.archived))
            repo.topics = [
                str(topic) for topic in item.after.get("topics", repo.topics)
            ]

        executed_count += 1

    return BulkExecuteResponse(
        executed_count=executed_count,
        skipped_count=preview.skipped_count,
        items=preview.items,
    )


@router.post("/{repo_name}/collaborators", response_model=CollaboratorAssignResponse)
async def assign_collaborators(
    repo_name: str,
    payload: CollaboratorAssignRequest,
    github_token: str | None = Depends(get_github_token),
    _: User = Depends(require_roles(UserRole.ADMIN, UserRole.TEACHER)),
) -> CollaboratorAssignResponse:
    """Assign collaborators to a repository.

    This is the second step in the two-step workflow:
    1. Create repos (via POST /api/jobs/repos)
    2. Assign collaborators (via this endpoint)

    This allows inviting users to existing repos at any time.
    """
    if not github_token or not settings.github_org:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="GitHub token and organisation required for collaborator assignment.",
        )

    assigned: list[CollaboratorResult] = []
    failed: list[CollaboratorResult] = []

    for collaborator in payload.collaborators:
        # Validate username exists on GitHub first
        if not await check_user_exists(collaborator.username, github_token):
            failed.append(
                CollaboratorResult(
                    username=collaborator.username,
                    permission=collaborator.permission,
                    status="failed",
                    error_message=f"GitHub user '{collaborator.username}' does not exist.",
                )
            )
            continue

        # Check if user is already a collaborator and has the correct permission
        current_permission = await get_collaborator_permission(
            settings.github_org, repo_name, collaborator.username, github_token
        )

        if current_permission == collaborator.permission:
            # Already has correct permission, skip
            assigned.append(
                CollaboratorResult(
                    username=collaborator.username,
                    permission=collaborator.permission,
                    status="skipped",
                    error_message="Already has correct permission.",
                )
            )
            continue

        # Add/update collaborator
        try:
            success = await add_collaborator(
                settings.github_org,
                repo_name,
                collaborator.username,
                github_token,
                collaborator.permission,
            )
            if success:
                assigned.append(
                    CollaboratorResult(
                        username=collaborator.username,
                        permission=collaborator.permission,
                        status="success",
                    )
                )
            else:
                failed.append(
                    CollaboratorResult(
                        username=collaborator.username,
                        permission=collaborator.permission,
                        status="failed",
                        error_message="GitHub API returned unexpected status.",
                    )
                )

        except Exception as exc:
            failed.append(
                CollaboratorResult(
                    username=collaborator.username,
                    permission=collaborator.permission,
                    status="failed",
                    error_message=str(exc),
                )
            )

    return CollaboratorAssignResponse(
        repo_name=repo_name,
        assigned=assigned,
        failed=failed,
    )
