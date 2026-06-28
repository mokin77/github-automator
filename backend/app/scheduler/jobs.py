"""APScheduler job definitions for async repo creation and collaborator assignment."""

import asyncio
import logging
import time
from datetime import datetime, timezone
from typing import Any, Sequence

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlmodel import Session, select

from app.config import settings
from app.database import engine
from app.github_app.auth import get_installation_token
from app.jobs.models import CollaboratorAssignment, JobStatus, RepoCreationJob
from app.repos.github import add_collaborator, check_user_exists, create_repo
from app.webhooks.client import send_webhook

logger = logging.getLogger(__name__)


class CollaboratorAssignmentResult:
    """Result of a collaborator assignment attempt for use in async context."""

    def __init__(
        self,
        repo_name: str,
        username: str,
        permission: str,
        status: str,
        error_message: str | None = None,
    ):
        self.repo_name = repo_name
        self.username = username
        self.permission = permission
        self.status = status
        self.error_message = error_message


async def _process_single_repo(
    session: Session,
    job: RepoCreationJob,
    repo_config: dict[str, Any],
    token: str,
) -> dict[str, Any]:
    """Process creation of a single repository.

    Args:
        session: Database session
        job: The parent job
        repo_config: Repo configuration dict
        token: GitHub OAuth token

    Returns:
        Dict with repo_name, url, status, error (if failed)
    """
    repo_name = repo_config["repo_name"]
    template = repo_config.get("template")
    private = repo_config.get("private", True)

    try:
        result = await create_repo(
            org=settings.github_org or "",
            repo_name=repo_name,
            token=token,
            private=private,
            template_repo=template,
        )

        repo_url = (
            result.get("html_url")
            or result.get("clone_url")
            or f"https://github.com/{settings.github_org}/{repo_name}"
        )

        return {
            "name": repo_name,
            "url": repo_url,
            "status": "success",
        }
    except Exception as exc:
        return {
            "name": repo_name,
            "error": str(exc),
            "status": "failed",
        }


async def _process_collaborator_assignment(
    session: Session,
    job: RepoCreationJob,
    repo_name: str,
    username: str,
    permission: str,
    token: str,
) -> CollaboratorAssignmentResult:
    """Process assignment of a single collaborator to a repo.

    Args:
        session: Database session
        job: The parent job
        repo_name: Repository name
        username: GitHub username
        permission: Permission level
        token: GitHub OAuth token

    Returns:
        CollaboratorAssignmentResult with result
    """
    if not await check_user_exists(username, token):
        return CollaboratorAssignmentResult(
            repo_name=repo_name,
            username=username,
            permission=permission,
            status="failed",
            error_message=f"GitHub user '{username}' does not exist.",
        )

    try:
        success = await add_collaborator(
            org=settings.github_org or "",
            repo_name=repo_name,
            username=username,
            token=token,
            permission=permission,
        )

        if success:
            return CollaboratorAssignmentResult(
                repo_name=repo_name,
                username=username,
                permission=permission,
                status="success",
                error_message=None,
            )
        else:
            return CollaboratorAssignmentResult(
                repo_name=repo_name,
                username=username,
                permission=permission,
                status="failed",
                error_message="GitHub API returned unexpected status.",
            )
    except Exception as exc:
        return CollaboratorAssignmentResult(
            repo_name=repo_name,
            username=username,
            permission=permission,
            status="failed",
            error_message=str(exc),
        )


async def process_repo_creation_job(job_id: int) -> None:
    """Process a single repo creation job.

    This function is called by the scheduler to process a job:
    1. Create all repositories
    2. Assign all collaborators
    3. Update job status
    4. Send webhook notification

    Args:
        job_id: The job ID to process
    """
    if not settings.github_org:
        logger.warning("No GitHub org configured, skipping job %s", job_id)
        return

    try:
        token = await get_installation_token()
    except RuntimeError as exc:
        logger.error("GitHub App auth failed for job %s: %s", job_id, exc)
        with Session(engine) as session:
            job = session.get(RepoCreationJob, job_id)
            if job is None or job.status != JobStatus.PENDING:
                return
            job.status = JobStatus.FAILED
            job.error_message = f"GitHub App auth failed: {exc}"
            job.completed_at = datetime.now(timezone.utc)
            session.add(job)
            session.commit()
        return

    with Session(engine) as session:
        job = session.get(RepoCreationJob, job_id)
        if job is None or job.status != JobStatus.PENDING:
            return

        job.status = JobStatus.PROCESSING
        job.started_at = datetime.now(timezone.utc)
        session.add(job)
        session.commit()

        created_repos: list[dict[str, Any]] = []
        failed_repos: list[dict[str, Any]] = []
        collaborator_assignments: list[CollaboratorAssignmentResult] = []

        for repo_config in job.repos:
            repo_result = await _process_single_repo(
                session, job, dict(repo_config), token
            )

            if repo_result["status"] == "success":
                created_repos.append(repo_result)

                for collab in repo_config.get("collaborators", []):
                    assignment = await _process_collaborator_assignment(
                        session=session,
                        job=job,
                        repo_name=repo_config["repo_name"],
                        username=collab["username"],
                        permission=collab["permission"],
                        token=token,
                    )
                    collaborator_assignments.append(assignment)
            else:
                failed_repos.append(repo_result)

        job.created_repos = created_repos
        job.failed_repos = failed_repos
        job.collaborator_assignments = [
            {
                "repo_name": ca.repo_name,
                "username": ca.username,
                "permission": ca.permission,
                "status": ca.status,
                "error_message": ca.error_message,
            }
            for ca in collaborator_assignments
        ]

        if failed_repos:
            job.status = JobStatus.FAILED
            job.error_message = f"Failed to create {len(failed_repos)} repo(s)"
        else:
            job.status = JobStatus.COMPLETED

        job.completed_at = datetime.now(timezone.utc)

        session.add(job)
        session.commit()

        if job.webhook_url:
            webhook_payload = {
                "event": "job.completed" if job.status == JobStatus.COMPLETED else "job.failed",
                "job_id": job.id,
                "status": job.status.value,
                "timestamp": job.completed_at.isoformat() if job.completed_at else "",
                "summary": {
                    "repos_created": len(created_repos),
                    "repos_failed": len(failed_repos),
                    "collaborators_assigned": len(
                        [
                            ca
                            for ca in collaborator_assignments
                            if ca.status == "success"
                        ]
                    ),
                    "collaborators_failed": len(
                        [ca for ca in collaborator_assignments if ca.status == "failed"]
                    ),
                },
            }
            await send_webhook(job.webhook_url, webhook_payload)


def setup_scheduler(scheduler: AsyncIOScheduler) -> None:
    """Setup APScheduler with job processing.

    Args:
        scheduler: AsyncIOScheduler instance
    """

    async def process_pending_jobs() -> None:
        """Check for and process pending jobs."""
        with Session(engine) as session:
            pending_jobs: Sequence[RepoCreationJob] = session.exec(
                select(RepoCreationJob).where(
                    RepoCreationJob.status == JobStatus.PENDING
                )
            ).all()

            for job in pending_jobs:
                if job.id is None:
                    logger.error("Job has no id: %s, skipping.", job)
                    continue
                await process_repo_creation_job(job.id)
                await asyncio.sleep(0.1)

    scheduler.add_job(
        func=process_pending_jobs,
        trigger="interval",
        seconds=30,
        id="process_pending_jobs",
        name="Process pending repo creation jobs",
        replace_existing=True,
    )
