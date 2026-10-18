# STUDY SUSPECTS — gate tracker

Update this file with links to PRs, test outputs, and evidence when each gate is met. `PENDING` is the default; **do not mark complete without review**.

| Gate (Africa/Cairo) | Student 1 | Student 2 | Student 3 | Integration verdict |
|---|---|---|---|---|
| R — 20 Oct 20:00 | PENDING | PENDING | PENDING | PENDING |
| B — 24 Oct 20:00 | PENDING | PENDING | PENDING | PENDING |
| I — 28 Oct 20:00 | PENDING | PENDING | PENDING | PENDING |
| M1 — 31 Oct 18:00 | PENDING | PENDING | PENDING | PENDING |
| M2 — 14 Nov 20:00 | PENDING | PENDING | PENDING | PENDING |
| M3 — 28 Nov 20:00 | PENDING | PENDING | PENDING | PENDING |
| Final — 19 Dec | PENDING | PENDING | PENDING | PENDING |

## Gate hand-in template (copy for each person each gate)
- Student:
- Gate:
- PR URL and reviewer:
- Demonstration video/screenshots link:
- Commands/tests run and results:
- Scope completed:
- Known problems / blockers / dependency owner:
- Reviewer reproduction outcome: ACCEPTED / NEEDS FIX / BLOCKED
- Next handoff to teammate:

## Known starter limitations (baseline)
- Source fixture is synthetic (Student 3 to replace before R gate approval).
- Frontend demo session is unauthenticated, ephemeral and meant for **local developer smoke testing only**.
- Backend real API routes return HTTP 501.
- No Supabase Auth/Storage, PostgreSQL migrations, user ownership checks, live AI or real user study yet.
- Mock grading is heuristic and not an actual educational assessment.
