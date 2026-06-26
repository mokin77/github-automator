# Frontend SOLL

## Tech Stack

| Concern | Choice | Reason |
|---|---|---|
| Language | TypeScript (strict) | Type safety across the whole frontend |
| Framework | React + Vite | Fast builds, no SSR needed for a private admin tool |
| State — server | TanStack Query | GitHub API response caching, background refetch, pagination |
| State — UI | Zustand | Lightweight global state for selections, filters, bulk action state |
| UI components | shadcn/ui | Modern, clean, fully customizable, non-cluttered |
| Tables / bulk ops | TanStack Table | Built for filtering, sorting, multi-row selection |
| Routing | TanStack Router | Type-safe, no magic strings |
| HTTP client | ky or native fetch | Thin wrapper, works well with TanStack Query |
| Hosting | Azure Static Web Apps | Simple static deployment, fits Azure infra |

## What the frontend is responsible for
- All UI rendering and user interaction
- GitHub API calls for repo operations (using user OAuth token from backend session)
- Search, filter, and bulk selection logic
- Bulk action preview/summary before execution
- CSV import UI and upload
- Moodle manual import trigger
- Displaying logs and "needs review" queue

## Key design principles
- No SSR — pure SPA (Vite build output)
- TanStack Query handles all caching and background refresh (keeps search fast)
- shadcn/ui keeps the design clean and consistent without a heavy theme system
- TanStack Table handles bulk selection state and per-row before/after diff in preview

---

## Folder Structure

```
frontend/
├── src/
│   ├── main.tsx                        # App entry, TanStack Router + Query providers
│   ├── router.tsx                      # Route tree definition
│   ├── api/                            # Raw API call functions (one file per domain)
│   │   ├── client.ts                   # Base fetch wrapper with auth headers + error handling
│   │   ├── repos.ts
│   │   ├── imports.ts
│   │   ├── mappings.ts
│   │   ├── logs.ts
│   │   ├── needs-review.ts
│   │   └── users.ts
│   ├── hooks/                          # TanStack Query hooks (wrap api/ functions)
│   │   ├── useRepos.ts
│   │   ├── useImports.ts
│   │   ├── useMappings.ts
│   │   ├── useLogs.ts
│   │   ├── useNeedsReview.ts
│   │   └── useUsers.ts
│   ├── store/                          # Zustand stores for UI-only state
│   │   ├── repoSelectionStore.ts       # Which repos are selected for bulk action
│   │   └── filterStore.ts             # Active search/filter values
│   ├── pages/                          # One folder per route
│   │   ├── auth/
│   │   │   └── LoginPage.tsx
│   │   ├── repos/
│   │   │   ├── ReposPage.tsx           # Main repo list + filters
│   │   │   ├── RepoDetailPage.tsx      # Single repo view
│   │   │   └── BulkActionPage.tsx      # Preview → confirm → execute flow
│   │   ├── imports/
│   │   │   ├── ImportsPage.tsx         # Import history / batch list
│   │   │   ├── CsvImportPage.tsx
│   │   │   └── MoodleImportPage.tsx
│   │   ├── needs-review/
│   │   │   └── NeedsReviewPage.tsx
│   │   ├── mappings/
│   │   │   └── MappingsPage.tsx
│   │   ├── logs/
│   │   │   └── LogsPage.tsx
│   │   └── users/
│   │       └── UsersPage.tsx
│   ├── components/
│   │   ├── ui/                         # shadcn/ui generated components (do not edit manually)
│   │   ├── layout/
│   │   │   ├── AppShell.tsx            # Sidebar + topbar wrapper for authenticated pages
│   │   │   ├── Sidebar.tsx
│   │   │   └── Topbar.tsx
│   │   ├── repos/
│   │   │   ├── RepoTable.tsx           # TanStack Table with multi-select + sorting + filtering
│   │   │   ├── RepoFilters.tsx         # Filter bar (name, topic, language, date, template)
│   │   │   ├── BulkPreview.tsx         # Before→after summary, skipped rows, risk flags
│   │   │   └── ActiveRepoWarning.tsx   # Extra confirmation dialog for repos active < 14 days
│   │   ├── imports/
│   │   │   ├── CsvDropzone.tsx         # Drag-and-drop CSV upload
│   │   │   └── ImportBatchDetail.tsx   # Per-row status table for a batch
│   │   └── common/
│   │       ├── ConfirmDialog.tsx       # Reusable risky-action confirmation modal
│   │       └── RoleBadge.tsx           # Admin / Teacher / Read-only badge
│   ├── types/                          # TypeScript types mirroring backend Pydantic schemas
│   │   ├── repo.ts
│   │   ├── import.ts
│   │   ├── user.ts
│   │   └── log.ts
│   └── lib/
│       ├── schoolYear.ts              # School-year calc (mirrors backend logic)
│       └── utils.ts                   # cn() helper for shadcn, misc utilities
├── public/
├── index.html
├── vite.config.ts
├── tsconfig.json
├── package.json
└── components.json                    # shadcn/ui config
```

---

## Pages

| Route | Page | Role | Description |
|-------|------|------|-------------|
| `/login` | LoginPage | public | GitHub OAuth login button |
| `/` | ReposPage | all | Repo list with search, filter, multi-select |
| `/repos/:name` | RepoDetailPage | all | Single repo detail + topic management |
| `/repos/bulk` | BulkActionPage | teacher+ | Preview → confirm → execute bulk action |
| `/imports` | ImportsPage | teacher+ | Import batch history |
| `/imports/csv` | CsvImportPage | teacher+ | CSV upload + conflict review |
| `/imports/moodle` | MoodleImportPage | teacher+ | Moodle manual trigger + sync schedule |
| `/needs-review` | NeedsReviewPage | teacher+ | Queue of unresolved import rows |
| `/mappings` | MappingsPage | teacher+ | Email → GitHub username mapping table |
| `/logs` | LogsPage | admin | Operational log viewer |
| `/users` | UsersPage | admin | User list + role assignment |

---

## State split: TanStack Query vs Zustand

| What | Where | Why |
|------|-------|-----|
| Repo list from API | TanStack Query | Caching, background refetch, pagination |
| Single repo detail | TanStack Query | Same |
| Import batches | TanStack Query | Same |
| Which repos are selected | Zustand | Pure UI state, not server data |
| Active filter values | Zustand | Shared across RepoTable and RepoFilters |
| Bulk action payload being built | Zustand | Lives across preview → confirm steps |

---

## Key component flows

### Bulk action flow
1. `ReposPage` — user filters + selects rows in `RepoTable`
2. Selection stored in `repoSelectionStore` (Zustand)
3. User picks action → navigates to `/repos/bulk`
4. `BulkActionPage` calls `POST /repos/bulk/preview` → shows `BulkPreview`
5. If any repo active < 14 days → `ActiveRepoWarning` dialog
6. User confirms → `POST /repos/bulk/execute` → invalidate TanStack Query cache

### CSV import flow
1. `CsvImportPage` — `CsvDropzone` uploads file → `POST /imports/csv`
2. Backend returns batch with per-row status
3. Conflicts shown inline with confirm/skip per row
4. Rows with missing GitHub username go to needs-review queue
5. User navigates to `/needs-review` to resolve them

---

## Caching strategy

- Repo list: stale after **30 seconds**, background refetch on window focus
- Single repo: stale after **60 seconds**
- Import batches / logs: stale after **5 minutes** (less volatile)
- After any write (archive, visibility, topic change): immediately invalidate affected query keys
