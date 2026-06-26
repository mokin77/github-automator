# Backend SOLL
Should be easily maintainable
- not too many layers, but still architectually clean

Should return results fast 
- not long waiting times when getting a lot of results

Just enough rights for the token to authorize to Github

---

## Tech Stack

| Concern | Choice | Reason |
|---|---|---|
| Language | Python (strict typing) | Readable, fast to build, strong typing with Pydantic |
| Framework | FastAPI | Native Pydantic v2, async, auto OpenAPI docs |
| Data validation | Pydantic v2 (strict mode) | Single model layer for API + DB |
| GitHub API client | httpx | Async-native, pairs cleanly with FastAPI |
| Auth | Authlib | Handles GitHub OAuth token exchange server-side securely |
| Scheduler | APScheduler | Runs inside FastAPI process; no separate Celery/Redis needed at this scale |
| Database | PostgreSQL | Stores logs, needs-review queue, email→GitHub username mapping |
| ORM | SQLModel | Combines SQLAlchemy + Pydantic in one model; made by FastAPI author |
| Migrations | Alembic | Standard migration tool for SQLAlchemy-based setups |
| Containerisation | Docker | Single deployable image |
| Hosting | Azure Container Apps or App Service | Fits existing Azure infrastructure |
| DB hosting | Azure Database for PostgreSQL | Managed, fits Azure setup |

## What the backend is responsible for
- GitHub OAuth token exchange (secret never exposed to browser)
- Moodle scheduled sync (cron job, cannot run in browser)
- Operational logs storage (who, what, when, result)
- "Needs review" queue (import rows with missing/invalid GitHub usernames)
- Email → GitHub username mapping table

## What the backend is NOT responsible for
- GitHub repo CRUD (proxied from frontend using user OAuth token directly, or via backend endpoint — TBD per endpoint)
- Serving frontend assets (separate static deployment)

---

## Folder Structure

```
backend/
├── app/
│   ├── main.py                 # FastAPI app init, router registration
│   ├── config.py               # Settings via Pydantic BaseSettings (.env)
│   ├── database.py             # SQLModel engine + session dependency
│   ├── auth/
│   │   ├── router.py           # OAuth endpoints
│   │   ├── dependencies.py     # get_current_user, require_role guards
│   │   └── models.py           # User DB model
│   ├── repos/
│   │   ├── router.py           # Repo endpoints
│   │   ├── schemas.py          # Pydantic request/response models
│   │   └── github.py           # All GitHub API calls via httpx
│   ├── imports/
│   │   ├── router.py
│   │   ├── schemas.py
│   │   ├── csv_parser.py       # CSV validation + parsing
│   │   ├── moodle.py           # Moodle API client
│   │   └── models.py           # ImportBatch, ImportGroup, ImportGroupMember DB models
│   ├── mappings/
│   │   ├── router.py
│   │   ├── schemas.py
│   │   └── models.py           # StudentMapping DB model
│   ├── logs/
│   │   ├── router.py
│   │   ├── schemas.py
│   │   └── models.py           # OperationLog DB model
│   ├── needs_review/
│   │   ├── router.py
│   │   ├── schemas.py
│   │   └── models.py           # NeedsReviewItem DB model
│   ├── scheduler/
│   │   └── jobs.py             # APScheduler Moodle sync job
│   └── users/
│       ├── router.py
│       ├── schemas.py
│       └── models.py           # User role management
├── alembic/
│   └── versions/
├── alembic.ini
├── Dockerfile
├── pyproject.toml
└── tests/
```

---

## Data Models

### User
Stored on first OAuth login, role assigned by admin.

```python
class User(SQLModel, table=True):
    id: int
    github_id: int          # unique
    github_username: str
    email: str
    role: Literal["admin", "teacher", "readonly"]
    created_at: datetime
    last_login: datetime
```

### StudentMapping
Email → GitHub username lookup table, built up over time from imports.

```python
class StudentMapping(SQLModel, table=True):
    id: int
    email: str              # unique
    github_username: str
    confirmed: bool         # manually confirmed or auto from import
    created_at: datetime
    updated_at: datetime
```

### ImportBatch
One record per import run (CSV upload or Moodle sync trigger).

```python
class ImportBatch(SQLModel, table=True):
    id: int
    source: Literal["csv", "moodle_manual", "moodle_scheduled"]
    triggered_by: int | None    # User.id, None for scheduled
    status: Literal["pending", "processing", "done", "failed"]
    school_year_override: str | None
    conflict_count: int
    skipped_count: int
    needs_review_count: int
    created_at: datetime
    completed_at: datetime | None
```

### ImportGroup + ImportGroupMember
Groups and their members as imported, linked to a batch.

```python
class ImportGroup(SQLModel, table=True):
    id: int
    batch_id: int           # FK ImportBatch
    course_code: str
    school_year: str        # e.g. "25"
    group_name: str

class ImportGroupMember(SQLModel, table=True):
    id: int
    group_id: int           # FK ImportGroup
    email: str
    github_username: str | None
    status: Literal["ok", "needs_review", "skipped"]
```

### NeedsReviewItem
Queue for import rows that could not be automatically resolved.

```python
class NeedsReviewItem(SQLModel, table=True):
    id: int
    batch_id: int
    raw_data: dict          # original CSV/Moodle row as JSON
    reason: str             # e.g. "missing github_username"
    resolved: bool
    resolved_by: int | None  # User.id
    created_at: datetime
```

### OperationLog
Write-once log of every risky or bulk action.

```python
class OperationLog(SQLModel, table=True):
    id: int
    user_id: int | None         # None for scheduled jobs
    action: str                  # e.g. "archive", "set_visibility", "bulk_topic_add"
    repo_name: str
    repo_github_id: int
    before_state: dict           # JSON snapshot
    after_state: dict
    status: Literal["success", "failed", "skipped"]
    error_message: str | None
    created_at: datetime
```

---

## API Endpoints

### Auth
| Method | Path | Description |
|--------|------|-------------|
| GET | `/auth/github` | Redirect to GitHub OAuth |
| GET | `/auth/github/callback` | Handle OAuth callback, set session cookie |
| GET | `/auth/me` | Return current user + role |
| POST | `/auth/logout` | Clear session |

### Repositories (GitHub proxy)
| Method | Path | Role | Description |
|--------|------|------|-------------|
| GET | `/repos` | all | List all org repos with filters (name, topic, language, date, template) |
| GET | `/repos/{name}` | all | Single repo detail |
| POST | `/repos` | teacher+ | Create one or more repos (optionally from template) |
| POST | `/repos/bulk/preview` | teacher+ | Dry-run: return per-repo before→after summary |
| POST | `/repos/bulk/execute` | teacher+ | Execute confirmed bulk action |
| PATCH | `/repos/{name}` | teacher+ | Update visibility or topics |
| POST | `/repos/{name}/archive` | teacher+ | Archive (warns if active in last 14 days) |
| POST | `/repos/{name}/unarchive` | teacher+ | Unarchive |
| POST | `/repos/{name}/collaborators` | teacher+ | Assign student collaborators (second step) |

### Imports
| Method | Path | Role | Description |
|--------|------|------|-------------|
| POST | `/imports/csv` | teacher+ | Upload and process CSV |
| POST | `/imports/moodle` | teacher+ | Trigger manual Moodle import |
| GET | `/imports/batches` | teacher+ | List import batches |
| GET | `/imports/batches/{id}` | teacher+ | Batch detail + per-row status |

### Needs Review
| Method | Path | Role | Description |
|--------|------|------|-------------|
| GET | `/needs-review` | teacher+ | List unresolved items |
| PATCH | `/needs-review/{id}` | teacher+ | Resolve item (provide correct github_username) |

### Student Mappings
| Method | Path | Role | Description |
|--------|------|------|-------------|
| GET | `/mappings` | teacher+ | List email→username mappings |
| POST | `/mappings` | teacher+ | Add mapping manually |
| PATCH | `/mappings/{id}` | teacher+ | Update mapping |

### Logs
| Method | Path | Role | Description |
|--------|------|------|-------------|
| GET | `/logs` | admin | List operational logs (filterable by action, repo, user, date) |

### Users (admin only)
| Method | Path | Role | Description |
|--------|------|------|-------------|
| GET | `/users` | admin | List users |
| PATCH | `/users/{id}` | admin | Update role |

---

## Auth & Security Notes
- GitHub OAuth client secret stored in env var only, never in code
- Session stored server-side (signed cookie or Redis session — cookie for MVP)
- All write endpoints check role via `require_role` dependency
- GitHub API calls use the **user's own OAuth token** (scoped to their org access)
- Scheduler jobs use a **dedicated service account token** (minimal org scopes: repo + read:org)
- No secrets in logs

---

## School-Year Calculation

```python
def current_school_year() -> str:
    today = date.today()
    year = today.year
    # Aug-Dec: starting year is current year
    # Jan-Jul: starting year is previous year
    start = year if today.month >= 8 else year - 1
    return str(start)[-2:]  # "25" for 2025
```

