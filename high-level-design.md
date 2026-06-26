# IST
Enterprise (Education) Github organisation (limited seats of 409) used by a University.
Teachers -> owners/members
Students -> outside collaborators

Currently used types of repos:
- Teacher example projects (public)
- Teacher applications for internal use (currently private)
- Repos used by students for group assignments

Current scale: ~97 repos. Expected growth: 20-40 repos per 10-week module/semester as adoption increases.

---

# SOLL

## Deployment
- Web app hosted on **Azure** (non-prod + prod environments)
- Self-hosted deployment must also be supported
- Two environments from day one: **non-prod** and **prod**

## Authentication & Authorisation
- Login via **GitHub OAuth** only
- Three roles:

| Role | Rights |
|------|--------|
| Admin (2 org owners) | Full access to everything |
| Teacher | Create repos, search/filter, manage topics, import groups |
| Read-only | View only |

## Functional Requirements

### Repository Search & Filter
Search across ALL org repositories (private and public) by:
- Name
- Template used to create it
- Date created
- Language(s)
- Contributed to by self
- GitHub Topics (used for grouping/tagging)

Response time target: **< 1 second** for heavy searches, faster for lighter ones.
Strategy: cache org repo list, refresh on demand and on schedule.

### Grouping & Tagging
- Use **GitHub Topics** exclusively as the tag/group system
- No separate metadata stored in the app (except operational logs)

### Repository Actions
Single and bulk operations supported:
- Archive / Unarchive
- Make public / private
- Add/remove GitHub Topics (tags)
- Create repos (single or batch, optionally from a template — any template allowed)

**Confirmation rules:**
- Risky actions (archive, visibility change) always require confirmation
- Extra confirmation required when acting on a repo with activity in the **last 14 days**
- Low-risk actions (topic updates etc.) proceed without confirmation

**Archived repo rule:** repo must be explicitly unarchived before any edits can be applied.

**Bulk action preview/summary** (shown before execution):
1. Total repos matched and selected
2. Per-repo before → after change
3. Skipped repos and reason (conflict, already archived, permission)
4. Risk flags (e.g. public → private, archive on active repo)
5. Estimated execution time and GitHub API call count
6. Final confirm button

### Repo Creation
- Create one or multiple repos in a single operation
- Template: teacher can pick any org template repo
- Naming convention: `COURSE-YY-GXX`
  - Example: `SEB-26-G03`
  - School-year rule: Sep–Jul maps to the starting year (Sep 2025–Jul 2026 = `25`); Aug onwards = next year suffix
- **Two-step flow:**
  1. Create repos (fast, isolated)
  2. Assign student collaborators as a separate job (reduces failure blast radius)
- Default student permission: **write**, with option to upgrade to **maintain** per group

### Student Group Management

**Import sources:**
1. CSV upload
2. Moodle LMS (manual import + scheduled sync)

**Required import fields per group:**
- Course code
- School year (auto-detected from current date with global override option)
- Group name
- Student emails
- GitHub usernames (primary key for access)

**Conflict resolution:**
- Manual import → ask for confirmation per conflict
- Automated Moodle sync → skip conflicts silently

**Username resolution:**
- GitHub username required in import (primary identifier)
- Email used for validation and communication
- Rows with missing or invalid GitHub usernames go into a **"needs review" queue** for manual fix
- Email → GitHub username mapping table maintained for auto-suggestions

### Logging
- Phase 1: Operational logs for all write actions (who, what, when, result)
- Phase 2 (future): Full audit trail with before/after state

## Non-Functional Requirements
- Bulk operations on many repos must be fast and reliable
- UI: modern, clean, non-cluttered
- Search: < 1 second response time target
- All risky write actions require preview + confirmation
- No separate metadata outside GitHub where avoidable (stay inside GitHub ecosystem)

## Out of Scope (for now)
- GitHub Projects integration (to be evaluated)
- GitHub Education perks (to be evaluated)
- Audit trail (phase 2)
- Rollback of bulk actions (phase 2)
