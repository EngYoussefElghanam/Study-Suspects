# Integration Playbook (read before the first PR)

## Branch and ownership policy

- Feature branches: `s1/<feature>`, `s2/<feature>`, `s3/<feature>`. Never commit directly to `main`.
- PR title: `[S1|S2|S3] Gate N — concise change`. Every PR links a checklist, demo screenshot or clip, and test output.
- Owner edits exclusively their assigned source directories **except** explicitly shared files; shared edits require both affected owners to approve the PR.
- Shared: `frontend/src/types/contracts.ts`, `frontend/src/lib/api.ts`, `frontend/src/app/layout.tsx`, `frontend/src/app/globals.css`, package manifests/lockfiles, `backend/app/main.py`, docs/API_CONTRACT.md, CI and tests. Student 2 is integration coordinator; Student 3 reviews AI-related schema changes and Student 1 reviews client contract changes.
- Directory ownership minimizes conflicts, but it does not guarantee zero merge conflicts. Rebase regularly and run tests.

## Development sequence

1. Start both servers with README instructions. Run local Next mock round (no backend required) and backend health.
2. Student 3 sends **public fixtures** and separate **server-only private rubric fixtures**. Never add hidden keys to `src/mocks`, React imports or public directory.
3. Student 2 builds secure FastAPI endpoints with harmless fixture responses while the AI service is incomplete. They must not return a `200` that implies AI ran when only dummy output exists; label or limit demo mode appropriately.
4. Student 1 uses the single `roundApi` adapter; avoid raw `fetch` scattered across components.
5. Students 2 and 3 integrate in a short-lived branch, then Student 1 tests live mode using a real Supabase user session.

## Security minimum for live mode (Milestone 2)

- Verified Supabase Auth `/auth/v1/user` token introspection (or a correctly validated issuer/audience/JWKS implementation); reject missing/expired/invalid credentials (never treat a random header as identity).
- Query every document/concept/round with authorization constrained to current user; add server-side storage access rules.
- Store documents in private buckets, use server-side authorized downloads or short-lived signed URLs, and restrict uploads by type/size.
- Every LLM invocation gets only necessary text passages; source documents are untrusted text and cannot replace system policies or obtain answers.
- Keep separate `PUBLIC` fields for student consumption versus `PRIVATE` answer key fields in the database and serializers.
- In production mock routes return 404; do not rely on them for public deployment. Demo grading uses a trivial regex heuristic and is **not educationally validated**.
- PDF excerpt citations must be exact substrings on the correct pages, followed by human evaluation for semantic correctness.

## Definition of Done for every PR

- [ ] Changes confined to owned paths or shared edits approved in PR
- [ ] Command to verify documented and repeatable
- [ ] Tests pass and screenshots/video provided where UI changed
- [ ] Errors, invalid inputs and loading are handled (if applicable)
- [ ] No real secrets, `node_modules`, uploaded lecture files or `.env` committed
- [ ] API response types and security rules remain compatible
- [ ] Any blocking dependency sent to both affected team members the same day

## Gate evidence location

Attach evidence to PRs and update `docs/gates/GATE_TRACKER.md` with links. Screenshots/videos can be stored in GitHub issue/PR comments rather than bloating repository history.
