# STUDENT 1 | Investigation Arena UI, State & Accessibility

**Project:** Study Suspects  
**Role:** UI engineer — investigation screens and end-to-end learner interaction  
**Start:** 19 Oct 2026  
**Timezone:** Cairo  
**Owned paths:** `frontend/src/app/investigate/[roundId]/`, `frontend/src/components/investigation/`  
**Shared imports (review before editing):** `frontend/src/types/contracts.ts`, `frontend/src/lib/api.ts`, `frontend/src/mocks/seed_rounds.json` (fixture owner: Student 3)

## Mission / final hand-in
Deliver a responsive, keyboard-accessible investigation experience: two suspect cards, three typed questions maximum, source citations, early diagnosis, explanation + application answer, source-linked feedback and dispute action. Integrate through the `roundApi` adapter, not direct scattered HTTP calls. The user must never see the hidden answer key before submission.

**Starter included:** `InvestigationClient`, `SuspectArena`, `SourceDrawer`, `DiagnosisModal`, `FeedbackReport` provide an intentionally simple synthetic local demo. **Your work is to improve and finish these—not to claim the prototype equals a polished/real-integrated feature.** The private fixture is server-only. The demonstration can already run from `/investigate/demo-tcp-handshake` in mock mode.

## Deliverables and dated acceptance gates

### R — Tue 20 Oct, 20:00 (handoff 1)
- [ ] Read `docs/API_CONTRACT.md` and confirm the public round response contains only student-visible data.
- [ ] Run `npm run dev`, complete synthetic demo in browser and save a 60s video; run `npm run typecheck`.
- [ ] Commit low-fidelity wireframes for desktop and mobile in `docs/gates/evidence/` **or link in PR** (arena, citation drawer, submission, feedback); add a user journey diagram from workspace → round → feedback.
- [ ] Identify >=3 UI problems in starter and propose fixes (e.g. tabs on mobile, question-count position, loading, source citation targeting).

**Handover:** PR/issue with video, wireframes, journey map, typecheck output, TODO list. **Reviewer:** Student 2.

### B — Sat 24 Oct, 20:00 (handoff 2)
- [ ] Responsive arena: side-by-side desktop, easily navigable suspect tabs on mobile.
- [ ] Persistent top bar with concept title, `3/3 → 0/3` question counter and early “Ready to Diagnose”.
- [ ] Question form: trim/length validation; disable while asking, show loading state, preserve existing dialogue and handle 409 cap errors.
- [ ] Citation controls open the **specific** source passage in a drawer with accessible focus and dismiss behavior; no page-only misleading citation.
- [ ] API adapter is the only source of round data; mock fixture still works offline without OpenAI or FastAPI.

**Handover:** PR, screenshot on 375px and 1280px viewports, 2-minute demo, typecheck result. **Reviewer:** Student 3 (content) + Student 2 (integration).

### I — Wed 28 Oct, 20:00 (handoff 3)
- [ ] Submission screen: pick suspect A/B, required explanation, required application answer; early submission works with <3 questions.
- [ ] Feedback screen: `Concept Completed` vs `Successfully Applied`, citations, answer reveal **only** after POST submit, dispute reason selector.
- [ ] Handle no round, slow responses, failed question, failed grade, double click, reload, and exhausted question cap.
- [ ] Confirm keyboard navigation (Tab/Shift+Tab, Enter, Escape), form labels, live regions and visible focus.
- [ ] Run same steps for **five Student 3 cases** once they are delivered; if a fixture isn't ready, record blocker and demonstrate at least first verified one.

**Handover:** PR + 2-minute narrated run of one complete round + error-state screenshots; update gate tracker. **Reviewer:** Student 2.

### M1 — Sat 31 Oct, 18:00
- [ ] Demonstrate integrated journey from Student 2's workspace into `investigate/[roundId]` and through feedback (fixed-source case accepted).
- [ ] Demonstrate 3/3 cap and early submission; correct source drawer; no answer-key leakage in JS bundle/DevTools.
- [ ] No uncaught runtime or console errors in the demo; typecheck and build pass.
- [ ] List remaining differences between mock mode and live backend mode in PR for M2.

**Deliver:** playable prototype link/local instructions, video, source PR, validation checklist. **Gate approved by:** Student 2 + a second team member.

### M2 — Sat 14 Nov, 20:00
- [ ] Replace mock fetch with authenticated real backend transport via existing adapter; don't break request/response fields.
- [ ] Test server-enforced question cap, refresh/resume, correct/incorrect diagnosis, input validation, network timeout, real disputes.
- [ ] Run real cases from Student 3 with source citations mapped to the exact passage.

### M3 — Sat 28 Nov, 20:00
- [ ] Accessibility pass with keyboard-only and axe/Lighthouse checks against **WCAG 2.2 AA** relevant criteria; document limitations.
- [ ] Final mobile/tablet/desktop polish, empty/loading/error states, clear feedback, no regressions.
- [ ] Produce screenshots and accessibility/fix log for final HCI report.

## Mandatory acceptance scenarios

| ID | Given | When | Expected |
|---|---|---|---|
| UI-1 | A fresh round | Open page | Two suspects, counter `3`, and citations load |
| UI-2 | 3 questions asked | Try fourth | Button disabled, server rejects even if UI bypassed |
| UI-3 | 1 question asked | Click Ready to Diagnose | Three-field submission shown; no loss of state |
| UI-4 | Citation badge clicked | Open drawer | Correct page **and passage** shown |
| UI-5 | Before submission | Inspect API responses/DevTools | No hidden answer key or flawed-suspect field |
| UI-6 | After submission | Reload | Feedback remains available from server |
| UI-7 | Network fails | Ask question | Visible, non-destructive retry UX |

## Dependencies and rules
- Student 3 owns seed content. Send your exact fixture requirements on **Oct 19** and use the current synthetic case until a verified real lecture case arrives.
- Student 2 owns live auth and REST endpoints. Live integration waits until their authenticated endpoints are available; don't bypass with service-role keys or hardcoded credentials.
- Changes to `src/types/contracts.ts`, `src/lib/api.ts`, globals or package manifests must go through shared-review PR.
- Every checkpoint requires PR, evidence, test command and explicit blockers, not just a Discord “done.”
