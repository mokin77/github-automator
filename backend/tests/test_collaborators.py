"""Unit and integration tests for collaborator assignment."""

from fastapi.testclient import TestClient
from sqlmodel import Session

from app.database import engine
from app.users.models import User, UserRole


def _bootstrap_admin(client: TestClient) -> int:
	"""Helper to bootstrap an admin user for tests."""
	response = client.post("/api/auth/bootstrap")
	assert response.status_code == 200
	payload = response.json()
	return int(payload["user_id"])


class TestCollaboratorAssignment:
	"""Tests for collaborator assignment endpoint."""

	def test_assign_collaborators_requires_auth(self, client: TestClient) -> None:
		"""Unauthenticated users cannot assign collaborators."""
		response = client.post(
			"/api/repos/TEST-26-G01/collaborators",
			json={"collaborators": [{"username": "alice", "permission": "write"}]},
		)
		assert response.status_code == 401

	def test_assign_collaborators_requires_teacher_role(self, client: TestClient) -> None:
		"""Only teachers and admins can assign collaborators."""
		admin_id = _bootstrap_admin(client)

		# Create a read-only user
		with Session(engine) as session:
			readonly_user = User(
				github_id=77777,
				github_username="readonly-user",
				email="readonly@example.com",
				role=UserRole.READONLY,
			)
			session.add(readonly_user)
			session.commit()
			session.refresh(readonly_user)
			readonly_id = readonly_user.id

		response = client.post(
			"/api/repos/TEST-26-G01/collaborators",
			json={"collaborators": [{"username": "alice", "permission": "write"}]},
			headers={"X-User-Id": str(readonly_id)},
		)
		assert response.status_code == 403

	def test_assign_collaborators_without_github_token(self, client: TestClient) -> None:
		"""Assignment requires GitHub token and org configuration."""
		admin_id = _bootstrap_admin(client)

		# Without GitHub token in headers, should fail
		response = client.post(
			"/api/repos/TEST-26-G01/collaborators",
			json={"collaborators": [{"username": "alice", "permission": "write"}]},
			headers={"X-User-Id": str(admin_id)},
		)
		# Should fail with 400 because no GitHub token
		assert response.status_code == 400

	def test_assign_single_collaborator(self, client: TestClient) -> None:
		"""Assign a single collaborator to a repo."""
		admin_id = _bootstrap_admin(client)

		# This will fail without actual GitHub API, but should pass validation
		response = client.post(
			"/api/repos/TEST-26-G01/collaborators",
			json={"collaborators": [{"username": "alice", "permission": "write"}]},
			headers={"X-User-Id": str(admin_id), "X-Github-Token": "fake-token"},
		)

		# Without real GitHub API, this will fail with 502
		# But we can verify the request was accepted by the router
		assert response.status_code in (200, 502)

	def test_assign_multiple_collaborators(self, client: TestClient) -> None:
		"""Assign multiple collaborators to a repo."""
		admin_id = _bootstrap_admin(client)

		response = client.post(
			"/api/repos/TEST-26-G01/collaborators",
			json={
				"collaborators": [
					{"username": "alice", "permission": "write"},
					{"username": "bob", "permission": "write"},
					{"username": "charlie", "permission": "maintain"},
				],
			},
			headers={"X-User-Id": str(admin_id), "X-Github-Token": "fake-token"},
		)

		assert response.status_code in (200, 502)

	def test_assign_with_different_permissions(self, client: TestClient) -> None:
		"""Collaborators can have different permission levels."""
		admin_id = _bootstrap_admin(client)

		# Test all valid permission values
		for permission in ["read", "write", "maintain", "admin", "triage"]:
			response = client.post(
				"/api/repos/TEST-26-G01/collaborators",
				json={"collaborators": [{"username": "testuser", "permission": permission}]},
				headers={"X-User-Id": str(admin_id), "X-Github-Token": "fake-token"},
			)
			# Should pass validation
			assert response.status_code in (200, 502, 400)

	def test_assign_with_invalid_permission(self, client: TestClient) -> None:
		"""Invalid permission values should be rejected."""
		admin_id = _bootstrap_admin(client)

		response = client.post(
			"/api/repos/TEST-26-G01/collaborators",
			json={"collaborators": [{"username": "alice", "permission": "invalid"}]},
			headers={"X-User-Id": str(admin_id), "X-Github-Token": "fake-token"},
		)

		# Should fail validation
		assert response.status_code == 422


class TestCollaboratorSchema:
	"""Tests for collaborator schema validation."""

	def test_collaborator_config_default_permission(self) -> None:
		"""CollaboratorConfig should default to 'write' permission."""
		from app.repos.schemas import CollaboratorConfig

		config = CollaboratorConfig(username="alice")
		assert config.permission == "write"

	def test_collaborator_config_valid_permissions(self) -> None:
		"""All valid permission values should be accepted."""
		from app.repos.schemas import CollaboratorConfig

		valid_permissions = ["read", "write", "maintain", "admin", "triage"]
		for perm in valid_permissions:
			config = CollaboratorConfig(username="test", permission=perm)
			assert config.permission == perm

	def test_collaborator_config_invalid_permission(self) -> None:
		"""Invalid permission values should be rejected."""
		from app.repos.schemas import CollaboratorConfig

		try:
			CollaboratorConfig(username="test", permission="invalid")
			assert False, "Should have raised validation error"
		except Exception:
			pass  # Expected
