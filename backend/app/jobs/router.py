"""Job endpoints for async repo creation and collaborator assignment."""

from datetime import timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlmodel import Session, select

from app.auth.dependencies import get_current_user, require_roles
from app.config import settings
from app.database import get_session
from app.jobs.models import CollaboratorAssignment, JobStatus, RepoConfigDB, RepoCreationJob
from app.jobs.schemas import (
	JobCreateRequest,
	JobCreateResponse,
	JobDetailResponse,
	JobListParams,
	JobListResponse,
	JobRetryResponse,
	JobSummary,
)
from app.repos.github import add_collaborator, check_user_exists, create_repo
from app.users.models import User, UserRole

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("/repos", response_model=JobCreateResponse, status_code=status.HTTP_202_ACCEPTED)
def create_job(
	payload: JobCreateRequest,
	session: Session = Depends(get_session),
	user: User = Depends(get_current_user),
) -> JobCreateResponse:
	"""Create an async job for repo creation and collaborator assignment.
	
	This is the main endpoint for the two-step flow:
	- If collaborators are provided in repo configs, they will be assigned as part of the job
	- If no collaborators, only repos will be created
	- Returns immediately with job_id; use GET /jobs/{job_id} to check status
	"""
	if not user.id:
		raise HTTPException(
			status_code=status.HTTP_400_BAD_REQUEST,
			Detail="Authenticated user required.",
		)

	# Create job record
	job = RepoCreationJob(
		user_id=user.id,
		status=JobStatus.PENDING,
		repos=[
			RepoConfigDB(
				repo_name=repo.repo_name,
				template=repo.template,
				private=repo.private,
				collaborators=[
					{"username": c.username, "permission": c.permission}
					for c in repo.collaborators
				],
			)
			for repo in payload.repos
		],
		webhook_url=payload.webhook_url,
	)

	session.add(job)
	session.commit()
	session.refresh(job)

	return JobCreateResponse(
		job_id=job.id,
		status="pending",
		message="Job queued for processing",
	)


@router.get("/{job_id}", response_model=JobDetailResponse)
def get_job(
	job_id: int,
	session: Session = Depends(get_session),
	user: User = Depends(get_current_user),
) -> JobDetailResponse:
	"""Get full details of a job."""
	job = session.get(RepoCreationJob, job_id)
	if job is None:
		raise HTTPException(
			status_code=status.HTTP_404_NOT_FOUND,
			Detail=f"Job {job_id} not found.",
		)

	# Convert stored data to response format
	return JobDetailResponse(
		id=job.id,
		user_id=job.user_id,
		status=job.status.value,
		webhook_url=job.webhook_url,
		repos=[
			{
				"repo_name": r.repo_name,
				"template": r.template,
				"private": r.private,
				"collaborators": r.collaborators,
			}
			for r in job.repos
		],
		created_repos=job.created_repos,
		failed_repos=job.failed_repos,
		collaborator_assignments=[
			{
				"repo_name": ca.repo_name,
				"username": ca.username,
				"permission": ca.permission,
				"status": ca.status,
				"error_message": ca.error_message,
			}
			for ca in job.collaborator_assignments
		],
		created_at=job.created_at,
		started_at=job.started_at,
		completed_at=job.completed_at,
		error_message=job.error_message,
		retry_count=job.retry_count,
	)


@router.get("", response_model=JobListResponse)
def list_jobs(
	status: str | None = Query(default=None),
	user_id: int | None = Query(default=None),
	limit: int = Query(default=100, ge=1, le=500),
	offset: int = Query(default=0, ge=0),
	session: Session = Depends(get_session),
	user: User = Depends(get_current_user),
) -> JobListResponse:
	"""List jobs with optional filters."""
	query = select(RepoCreationJob)

	if status:
		query = query.where(RepoCreationJob.status == JobStatus(status))
	if user_id:
		query = query.where(RepoCreationJob.user_id == user_id)

	query = query.order_by(RepoCreationJob.created_at.desc())
	query = query.limit(limit).offset(offset)

	jobs = session.exec(query).all()

	items = [
		JobSummary(
			id=job.id,
			user_id=job.user_id,
			status=job.status.value,
			repo_count=len(job.repos),
			collaborator_count=len(job.collaborator_assignments),
			created_at=job.created_at,
			completed_at=job.completed_at,
		)
		for job in jobs
	]

	# Get total count for pagination
	total_query = select(RepoCreationJob)
	if status:
		total_query = total_query.where(RepoCreationJob.status == JobStatus(status))
	if user_id:
		total_query = total_query.where(RepoCreationJob.user_id == user_id)
	total = session.exec(total_query).count()

	return JobListResponse(total=total, items=items)


@router.post("/{job_id}/retry", response_model=JobRetryResponse)
def retry_job(
	job_id: int,
	session: Session = Depends(get_session),
	user: User = Depends(require_roles(UserRole.ADMIN)),
) -> JobRetryResponse:
	"""Retry a job that failed or is pending retry.
	
	Admin-only endpoint.
	"""
	job = session.get(RepoCreationJob, job_id)
	if job is None:
		raise HTTPException(
			status_code=status.HTTP_404_NOT_FOUND,
			Detail=f"Job {job_id} not found.",
		)

	if job.status not in (JobStatus.FAILED, JobStatus.PENDING_RETRY):
		raise HTTPException(
			status_code=status.HTTP_400_BAD_REQUEST,
			Detail=f"Cannot retry job with status '{job.status.value}'. Only failed or pending_retry jobs can be retried.",
		)

	# Reset status for retry
	job.status = JobStatus.PENDING
	job.started_at = None
	job.completed_at = None
	job.error_message = None
	job.created_repos = []
	job.failed_repos = []
	job.collaborator_assignments = []
	job.retry_count += 1

	session.add(job)
	session.commit()
	session.refresh(job)

	return JobRetryResponse(
		success=True,
		message=f"Job {job_id} queued for retry",
		job_id=job.id,
	)
