from fastapi.testclient import TestClient
from sqlmodel import Session

from app.database import engine
from app.users.models import User, UserRole


def _bootstrap_admin(client: TestClient) -> int:
    response = client.post("/api/auth/bootstrap")
    assert response.status_code == 200
    payload = response.json()
    assert payload["role"] == UserRole.ADMIN
    return int(payload["user_id"])


def test_health_endpoint(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_auth_me_returns_current_user(client: TestClient) -> None:
    admin_id = _bootstrap_admin(client)

    response = client.get("/api/auth/me", headers={"X-User-Id": str(admin_id)})
    assert response.status_code == 200

    payload = response.json()
    assert payload["id"] == admin_id
    assert payload["github_username"] == "local-admin"
    assert payload["role"] == UserRole.ADMIN


def test_repos_requires_auth(client: TestClient) -> None:
    response = client.get("/api/repos")
    assert response.status_code == 401


def test_repos_filters_work(client: TestClient) -> None:
    admin_id = _bootstrap_admin(client)

    response = client.get(
        "/api/repos",
        params={"topic": "group-project", "language": "Python"},
        headers={"X-User-Id": str(admin_id)},
    )
    assert response.status_code == 200

    payload = response.json()
    assert payload["total"] == 1
    assert payload["items"][0]["name"] == "SEB-26-G03"


def test_admin_can_update_user_role(client: TestClient) -> None:
    admin_id = _bootstrap_admin(client)

    with Session(engine) as session:
        teacher = User(
            github_id=2001,
            github_username="teacher-demo",
            email="teacher@example.edu",
            role=UserRole.READONLY,
        )
        session.add(teacher)
        session.commit()
        session.refresh(teacher)
        teacher_id = teacher.id

    assert teacher_id is not None

    response = client.patch(
        f"/api/users/{teacher_id}",
        json={"role": UserRole.TEACHER},
        headers={"X-User-Id": str(admin_id)},
    )
    assert response.status_code == 200

    payload = response.json()
    assert payload["id"] == teacher_id
    assert payload["role"] == UserRole.TEACHER


def test_non_admin_cannot_list_users(client: TestClient) -> None:
    admin_id = _bootstrap_admin(client)

    with Session(engine) as session:
        readonly_user = User(
            github_id=3001,
            github_username="readonly-demo",
            email="readonly@example.edu",
            role=UserRole.READONLY,
        )
        session.add(readonly_user)
        session.commit()
        session.refresh(readonly_user)
        readonly_id = readonly_user.id

    assert readonly_id is not None

    response = client.get("/api/users", headers={"X-User-Id": str(readonly_id)})
    assert response.status_code == 403

    # Sanity check admin can still list users.
    admin_response = client.get("/api/users", headers={"X-User-Id": str(admin_id)})
    assert admin_response.status_code == 200
    assert len(admin_response.json()) >= 2


def test_bulk_preview_returns_recent_activity_flag(client: TestClient) -> None:
    admin_id = _bootstrap_admin(client)

    response = client.post(
        "/api/repos/bulk/preview",
        json={
            "repo_names": ["SEB-26-G03"],
            "action": "archive",
        },
        headers={"X-User-Id": str(admin_id)},
    )
    assert response.status_code == 200

    payload = response.json()
    assert payload["contains_recent_activity"] is True
    assert payload["change_count"] == 1
    assert payload["items"][0]["active_recently"] is True


def test_bulk_execute_requires_force_for_recent_activity(client: TestClient) -> None:
    admin_id = _bootstrap_admin(client)

    response = client.post(
        "/api/repos/bulk/execute",
        json={
            "repo_names": ["SEB-26-G03"],
            "action": "archive",
            "force_recent_activity": False,
        },
        headers={"X-User-Id": str(admin_id)},
    )

    assert response.status_code == 409


def test_bulk_execute_updates_repo_visibility(client: TestClient) -> None:
    admin_id = _bootstrap_admin(client)

    execute_response = client.post(
        "/api/repos/bulk/execute",
        json={
            "repo_names": ["teacher-demo-fastapi"],
            "action": "set_visibility",
            "visibility": "private",
            "force_recent_activity": True,
        },
        headers={"X-User-Id": str(admin_id)},
    )
    assert execute_response.status_code == 200
    assert execute_response.json()["executed_count"] == 1

    repo_response = client.get(
        "/api/repos/teacher-demo-fastapi",
        headers={"X-User-Id": str(admin_id)},
    )
    assert repo_response.status_code == 200
    assert repo_response.json()["private"] is True
