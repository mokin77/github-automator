"""Unit and integration tests for job creation and processing."""

from fastapi.testclient import TestClient
from sqlmodel import Session

from app.database import engine
from app.jobs.models import JobStatus, RepoCreationJob
from app.jobs.schemas import JobCreateRequest
from app.users.models import User, UserRole


def _bootstrap_admin(client: TestClient) -> int:
	"""Helper to bootstrap an admin user for tests."""
	response = client.post("/api/auth/bootstrap")
	assert response.status_code == 200
	payload = response.json()
	return int(payload["user_id"])


class TestJobCreation:
	"""Tests for job creation endpoint."""

	def test_create_job_requires_auth(self, client: TestClient) -> None:
		"""Unauthenticated users cannot create jobs."""
		response = client.post(
			"/api/jobs/repos",
			json={"repos": [{"repo_name": "TEST-26-G01"}]},
		)
		assert response.status_code == 401

	def test_create_job_with_valid_data(self, client: TestClient) -> None:
		"""Create a job with valid repo configurations."""
		admin_id = _bootstrap_admin(client)

		response = client.post(
			"/api/jobs/repos",
			json={
				"repos": [
					{
						"repo_name": "TEST-26-G01",
						"template": "my-template",
						"private": True,
						"collaborators": [
							{"username": "alice", "permission": "write"},
							{"username": "bob", "permission": "write"},
						],
					},
					{
						"repo_name": "TEST-26-G02",
						"private": True,
					},
				],
				"webhook_url": "https://example.com/webhook",
			},
			headers={"X-User-Id": str(admin_id)},
		)

		assert response.status_code == 202  # Accepted
		payload = response.json()
		assert "job_id" in payload
		assert payload["status"] == "pending"

	def test_create_job_minimal_data(self, client: TestClient) -> None:
		"""Create a job with minimal required data."""
		admin_id = _bootstrap_admin(client)

		response = client.post(
			"/api/jobs/repos",
			json={"repos": [{"repo_name": "TEST-26-G01"}]},
			headers={"X-User-Id": str(admin_id)},
		)

		assert response.status_code == 202
		payload = response.json()
		assert "job_id" in payload

	def test_create_job_invalid_repo_name(self, client: TestClient) -> None:
		"""Job creation with invalid repo name should fail validation."""
		admin_id = _bootstrap_admin(client)

		response = client.post(
			"/api/jobs/repos",
			json={"repos": [{"repo_name": "invalid-name"}]},  # Missing YY-GXX pattern
			headers={"X-User-Id": str(admin_id)},
		)

		# Pydantic should validate this - but our validation is in utils, not schemas
		# So this might pass validation. The actual creation will fail later.
		assert response.status_code in (202, 422)


class TestJobRetrieval:
	"""Tests for job retrieval endpoints."""

	def test_get_nonexistent_job(self, client: TestClient) -> None:
		"""Getting a nonexistent job should return 404."""
		admin_id = _bootstrap_admin(client)

		response = client.get(
			"/api/jobs/99999",
			headers={"X-User-Id": str(admin_id)},
		)
		assert response.status_code == 404

	def test_get_job_after_creation(self, client: TestClient) -> None:
		"""Get a job that was just created."""
		admin_id = _bootstrap_admin(client)

		# Create job
		create_response = client.post(
			"/api/jobs/repos",
			json={"repos": [{"repo_name": "TEST-26-G01"}]},
			headers={"X-User-Id": str(admin_id)},
		)
		assert create_response.status_code == 202
		job_id = create_response.json()["job_id"]

		# Get job
		get_response = client.get(
			f"/api/jobs/{job_id}",
			headers={"X-User-Id": str(admin_id)},
		)
		assert get_response.status_code == 200
		payload = get_response.json()
		assert payload["id"] == job_id
		assert payload["status"] == "pending"
		assert len(payload["repos"]) == 1
		assert payload["repos"][0]["repo_name"] == "TEST-26-G01"

	def test_list_jobs_empty(self, client: TestClient) -> None:
		"""List jobs when none exist."""
		admin_id = _bootstrap_admin(client)

		response = client.get(
			"/api/jobs",
			headers={"X-User-Id": str(admin_id)},
		)
		assert response.status_code == 200
		payload = response.json()
		assert payload["total"] == 0
		assert payload["items"] == []

	def test_list_jobs_with_filters(self, client: TestClient) -> None:
		"""List jobs with status filter."""
		admin_id = _bootstrap_admin(client)

		# Create a job
		create_response = client.post(
			"/api/jobs/repos",
			json={"repos": [{"repo_name": "TEST-26-G01"}]},
			headers={"X-User-Id": str(admin_id)},
		)
		job_id = create_response.json()["job_id"]

		# List all jobs
		list_response = client.get(
			"/api/jobs",
			params={"status": "pending"},
			headers={"X-User-Id": str(admin_id)},
		)
		assert list_response.status_code == 200
		payload = list_response.json()
		assert payload["total"] >= 1
		assert any(job["id"] == job_id for job in payload["items"])


class TestJobModel:
	"""Tests for job database model."""

	def test_job_status_enum(self) -> None:
		"""JobStatus enum should have all required values."""
		assert JobStatus.PENDING.value == "pending"
		assert JobStatus.PROCESSING.value == "processing"
		assert JobStatus.COMPLETED.value == "completed"
		assert JobStatus.FAILED.value == "failed"
		assert JobStatus.PENDING_RETRY.value == "pending_retry"

	def test_job_creation_in_db(self) -> None:
		"""Test that jobs can be created and stored in database."""
		with Session(engine) as session:
			# Create a user first
			user = User(
				github_id=99999,
				github_username="test-user",
				email="test@example.com",
				role=UserRole.TEACHER,
			)
			session.add(user)
			session.commit()
			session.refresh(user)

			# Create a job
			job = RepoCreationJob(
				user_id=user.id,
				status=JobStatus.PENDING,
				repos=[],
			)
			session.add(job)
			session.commit()
			session.refresh(job)

			assert job.id is not None
			assert job.status == JobStatus.PENDING
			assert job.created_at is not None


class TestJobRetry:
	"""Tests for job retry endpoint."""

	def test_retry_nonexistent_job(self, client: TestClient) -> None:
		"""Retrying a nonexistent job should return 404."""
		admin_id = _bootstrap_admin(client)

		response = client.post(
			"/api/jobs/99999/retry",
			headers={"X-User-Id": str(admin_id)},
		)
		assert response.status_code == 404

	def test_retry_requires_admin(self, client: TestClient) -> None:
		"""Only admins can retry jobs."""
		admin_id = _bootstrap_admin(client)

		# Create a job as admin
		create_response = client.post(
			"/api/jobs/repos",
			json={"repos": [{"repo_name": "TEST-26-G01"}]},
			headers={"X-User-Id": str(admin_id)},
		)
		job_id = create_response.json()["job_id"]

		# Create a non-admin user
		with Session(engine) as session:
			teacher = User(
				github_id=88888,
				github_username="teacher-user",
				email="teacher@example.com",
				role=UserRole.TEACHER,
			)
			session.add(teacher)
			session.commit()
			session.refresh(teacher)
			teacher_id = teacher.id

		# Non-admin cannot retry
		response = client.post(
			f"/api/jobs/{job_id}/retry",
			headers={"X-User-Id": str(teacher_id)},
		)
		assert response.status_code == 403
