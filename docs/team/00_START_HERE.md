# Study Suspects | LIGHT, COMPLETE TEAM PLAN (19 Oct - 19 Dec 2026)

**Version:** 2.0 - replaces the overloaded 19 October task sheets.  
**Team:** Three engineering students working alongside lectures, coursework, and exam revision.  
**Weekly limit:** Plan for **6-8 focused hours per student per week**; aim for 6, use 8 only near a mandatory milestone.  
**Times:** All internal hand-ins below are **20:00 Africa/Cairo** unless marked as an official course date. **Check the actual university submission time**: these internal times are team coordination targets, not verified university portal cutoffs.

> **Main rule:** Build the smallest honest, demonstrable learning product. Finish the core feature set by **28 November**. Reserve **29 November - 18 December primarily for revision, real-user testing, bug fixes, documentation, and presentation practice**. Don't introduce new features during the final week.

## Read these first

1. `README.md` - run the Next.js/FastAPI starter locally.
2. `docs/API_CONTRACT.md` - shared frontend/backend contract; request changes by joint review.
3. Your role sheet: `01_STUDENT_1_INVESTIGATION_UI.md`, `02_STUDENT_2_PLATFORM.md` or `03_STUDENT_3_AI_HCI.md`.
4. `docs/team/04_MASTER_ROADMAP.md` - exact weeks, scope and buffers.
5. `docs/gates/GATE_TRACKER.md` - one place to record hand-in links and pass/block statuses.

## Definition of finished product (the course MVP)

A user can sign in, upload **selectable-text PDF or typed notes**, inspect page-linked extracted material, review/edit/approve concepts, start a case, investigate **two suspects**, ask **no more than three typed questions**, open exact source passages, select the mistaken suspect, explain why, solve a **separate application question**, receive two distinct outcomes (concept completed vs successfully applied), optionally dispute the feedback, and return to see or resume saved progress. For at least one supported lecture the full flow uses **real AI with validated sources**; a reviewed static case remains available as a dependable demo fallback. The team conducts **5-8 real usability sessions**, reports five HCI measures, and prepares a stable deployed demonstration.

**Out of scope unless explicitly approved after the MVP:** scanned PDF OCR, complex diagrams, arbitrary subject guarantees, vector database, payments, social features, elaborate gamification, complex multi-device live sync, AI tutors beyond the two-suspect mechanic, and native mobile apps.

## Who owns what?

| Member | Main job | Primary paths | Important boundary |
|---|---|---|---|
| **Student 1 - Investigation UI** | Responsive suspect game, user actions and result display | `frontend/src/app/investigate/[roundId]/`; `frontend/src/components/investigation/` | No secrets or private answer keys in browser |
| **Student 2 - Platform / integrator** | Account, PDF/notes intake, workspace, persisted rounds, protected API, deployment | `frontend/src/app/(workspace)/`; `frontend/src/components/workspace/`; `backend/app/api/`; `backend/app/models/`; `backend/app/services/` | Must check user ownership and enforce question cap server-side |
| **Student 3 - AI / content / HCI** | Verified seed cases, concept/case generation, dialogue, grading, user testing coordination | `backend/app/ai/`; `frontend/src/mocks/`; `frontend/server/fixtures/`; `docs/usability_and_hci_report.md` | Citations must exist *and* correctly support the content |

**Shared:** `frontend/src/types/contracts.ts`, `frontend/src/lib/api.ts`, `docs/API_CONTRACT.md`, application roots, dependency files, CI. For shared-file changes, notify the affected member before editing, and obtain one review. S2 coordinates integration but does **not** own everybody's bugs.

## Official dates and protected buffers

| Date | Course goal / team checkpoint | Required evidence | Protected time |
|---|---|---|---|
| **Oct 22 (Thu)** | Starter check + small first handoff | One running feature/check and a brief update per student | No perfect architecture demanded |
| **Oct 26 (Mon)** | Individual work complete for M1 | Each member has one usable deliverable | Oct 27-28 integration |
| **Oct 29 (Thu)** | **M1 feature freeze and demo rehearsal** | One coherent fixture-based path works | **Oct 29-31**: repairs and presentation only |
| **Oct 31 (Sat)** | **Milestone 1** - working UI, auth/upload/concept review as feasible and accurately reported | Live fixed-case demo + M1 checklist | No risky feature merges |
| **Nov 6 (Fri)** | AI generation/backend foundations | S2 real database/routes, S3 1 validated generated case, S1 API integration | Nov 7 catch-up |
| **Nov 11 (Wed)** | M2 integration handoff | Real end-to-end path demonstrated, clearly label any fallback | Nov 12-14 testing |
| **Nov 14 (Sat)** | **Milestone 2** - grounded AI, server assessment and progress/resume | Real AI case + documented results and initial HCI pilot | **Nov 12-14**: fixes only |
| **Nov 20 (Fri)** | Completion of remaining MVP features | Disputes, progress, responsive refinements, cases and initial testing | Nov 21 buffer |
| **Nov 25 (Wed)** | M3 release candidate | Public link and accessibility/security/AI checks | Nov 26-28 stabilization |
| **Nov 28 (Sat)** | **Milestone 3** - deployed, usable, validated | Stable prototype, source-quality tests, 5-8 sessions documented | **Nov 26-28**: no feature expansion |
| **Dec 4 (Fri)** | Revision/testing pass 1 | Usability-led fixes with before/after evidence | No new concepts |
| **Dec 11 (Fri)** | Final report + presentation draft | Report and slides at near-final quality | Dec 12 catch-up |
| **Dec 16 (Wed)** | Final rehearsal gate | Full timed demo, fallbacks, Q&A practice | Dec 17-18 buffer |
| **Dec 19 (Sat)** | **Final presentation** | Final demo, source repo, report, slides | No code changes except emergency fixes |

**Academic honesty:** The course proposal lists Google/email sign-in; the **earlier team-build reference** additionally schedules five manually reviewed demonstration cases by M1. This lighter schedule prioritizes **email sign-in and two verified cases by M1**, expanding to Google login and five cases later if feasible. **Ask the course instructor whether this staged scope is acceptable.** If not, redistribute other work, rather than silently saying unfinished functionality exists.

## Weekly workload and study-first rules

- Aim for **two 2-hour build sessions + one 1-2-hour testing/review session** per week. An optional extra hour covers unforeseen issues.
- Week of a hard university exam: tell the group **as early as possible**. Move work within the team; do not sacrifice mandatory coursework for optional features.
- **One hand-in per week**: one merged PR or a working feature branch link, 2-4 sentence update (`done / tested / blocked / next`) and, for UI, a screenshot. No daily meeting and no mandatory video recording for every micro-task.
- Hold **one 15-minute team sync per week**. Add a **20-30-minute integration run** before each milestone. Mention blockers asynchronously; don't wait for a scheduled call.
- The receiving student confirms dependencies (seed schema / API response) with a quick acknowledgment; don't ask someone to wait for a feature that hasn't been handed over.

## Priorities when time becomes scarce

**P0 (must ship)** = fixed-content playable flow; secure authentication; supported text/PDF upload; usable concept list; source citations; validated 3-question backend cap; diagnosis + application + separate feedback; saved progress; one real AI-backed path by M2; minimum HCI evaluation; working deployment/demo.  
**P1 (fit if possible)** = Google OAuth, dispute entry, nicer progress dashboard, five different verified cases, UI animations, extensive automated tests.  
**P2 (never block a deadline)** = decorative effects, advanced analytics, AI sophistication beyond the specified flow, any out-of-scope feature.

**Simplification rule:** If a P1 item needs >2 extra hours and threatens an upcoming gate, postpone it and record the limitation. Preserve correctness and the live demo. A mock flow must be labeled **mock**; never claim it is functioning live AI.

## Hand-in template (copy/paste in a PR or group chat)

```
Gate/date: 
My deliverable: 
Where to see it: <PR or path/link>
How I tested: <one command or short repeatable steps>
Status: PASS / NEEDS FIX / BLOCKED
One remaining issue (if any): 
Next dependency / who needs it: 
Estimated time spent this week: 
```

## Final gate rules

- **Pass**: teammate can reproduce the requested behavior; test evidence or an explicit manual test is present; no security/privacy violation.
- **Needs fix**: code exists but cannot be run, error is reproducible, or feature is inaccurately described.
- **Blocked**: name dependency, owner, and the latest date before the milestone when it must be resolved.
- **Never** commit OpenAI keys, Supabase service-role secrets, private student files, hidden answer keys into client code, or real students' identifiable HCI notes.

**Start with the individual sheets and follow the master roadmap.** This is a full A-to-Z plan for the course product, not a requirement to build a startup-grade service in nine weeks.
