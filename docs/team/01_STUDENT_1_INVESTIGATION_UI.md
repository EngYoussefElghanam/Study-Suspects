# STUDENT 1 | Investigation UI - Complete light assignment (A to Z)

**Role:** Investigation interface, accessibility, and learner journey.  
**Work target:** **~6 hours each week**; maximum planned 8 hours in milestone weeks.  
**Final finish date:** **Dec 11** for documentation/visuals; **Dec 16-19** for rehearsals and emergencies.  
**Owned code:** `frontend/src/app/investigate/[roundId]/` and `frontend/src/components/investigation/`. Shared API wrapper: `frontend/src/lib/api.ts` (**coordinate changes with S2**).  
**Start from the existing components:** `InvestigationClient.tsx`, `SuspectArena.tsx`, `SourceDrawer.tsx`, `DiagnosisModal.tsx`, `FeedbackReport.tsx`. Do not rewrite functioning parts just for style.

## Your finished deliverable

A student can complete a round smoothly on mobile or desktop: see two believable suspects, open exact source passage citations, ask at most three questions (or diagnose early), choose the incorrect suspect, explain the mistake, solve an application question, view distinct completion/application outcomes, and review progress after reloading. Keyboard access, understandable loading/errors, and a dispute action should work. Never display the private answer key before submitting.

## Week-by-week checklist

### 1 - Oct 19-25 | Understand, sketch, improve one thing (~5h)
- [ ] **Setup (1h):** Run `npm install`, `npm run dev`, and `npm run typecheck` with help from S2 if the environment fails. Visit `/investigate/demo-tcp-handshake` and complete one synthetic round.
- [ ] **User flow (2h):** Draw **two low-fidelity wireframes** (mobile and desktop arena), plus one small journey diagram `workspace -> suspects -> diagnosis -> feedback`. Simple Figma, paper photos, or diagrams are fine.
- [ ] **First improvement (2h):** Improve one confusing detail in existing UI: e.g., question counter visibility, mobile suspect tabs, or clear early diagnosis. Test one case.
- **Oct 22 early check:** Screenshot of running page + one sentence describing first improvement.
- **Oct 25 hand-in:** PR/branch with the improvement, links to two wireframes, and `npm run typecheck` result. **Accepted when:** a teammate can open the round and understand the 3-question workflow without instructions.

### 2 - Oct 26-31 | Complete fixed-content investigation flow (~6-8h)
- [ ] **Arena (2h):** Confirm two suspect cards render side-by-side on large screens, tabbed/stacked on a small screen; visible title and questions remaining.
- [ ] **Source and forms (2h):** Clicking a `[Page X]` citation shows the **correct text passage**, not simply a page number; diagnosis form requires selected suspect, explanation and application answer.
- [ ] **Feedback and tests (2h):** Confirm early submission with zero questions, exactly three questions, separate `Concept Completed` and `Successfully Applied` status, source feedback, no pre-submit answer leakage. Fix any broken interaction.
- **Coordinate:** use S3's first reviewed lecture case; if second case arrives late, avoid waiting for it.
- **Oct 26 hand-in:** A working fixed-case round + two screenshots (phone width and desktop).
- **Oct 29 freeze:** Stop adding features; Oct 29-30 = rehearse and fix bugs only.
- **Oct 31 M1:** Demonstrate the complete **fixed-content** round reachable from S2's workspace; describe any fake/mock components honestly. **Accepted when:** someone else can start, ask, diagnose, and get feedback in the browser.

### 3 - Nov 1-7 | Prepare for backend connection (~6h)
- [ ] **API adapter (3h):** Keep components calling `roundApi` from `frontend/src/lib/api.ts`. Switch one read path (`GET round`) to the real backend via the adapter after S2 provides it; do not scatter `fetch()` calls through components.
- [ ] **Loading/error (2h):** Add clear loading, retry, and not-found states that don't discard the student's typed answer.
- [ ] **Verification (1h):** Compare returned fields to `frontend/src/types/contracts.ts`; report discrepancies to S2 instead of silently changing the contract.
- **Nov 6 hand-in:** Demonstrate round loading via API adapter (real endpoint if available, otherwise clearly labeled stub), one failure state, and typecheck output. **Accepted when:** the same UI works with mock mode and does not need component rewrites for API mode.

### 4 - Nov 8-14 | End-to-end live round (~6-8h)
- [ ] **Live requests (3h):** Connect ask and submit via `roundApi`; show spinner while pending; prevent duplicate clicks locally (server provides authoritative cap).
- [ ] **Correct state (2h):** Render remaining question count from API responses, refresh an active round, and display saved feedback after completing it.
- [ ] **Edge cases (1h):** Show helpful errors for timeout/401/409; don't claim a question succeeded until confirmed by the server.
- **Nov 11 hand-in:** Full live-backed demonstration, or list exactly which live API is blocked. **Nov 12-14 freeze.**
- **Nov 14 M2:** Successful round using S2/S3 real endpoints with separate scores and no answer leak. **Accepted when:** a server rejection of question 4 is reflected in UI.

### 5 - Nov 15-21 | Finish nonessential but useful interaction (~5-6h)
- [ ] **Feedback quality (2h):** Improve layout for correct/incorrect explanations and application feedback so users understand both results separately.
- [ ] **Dispute UI (1-2h, P1):** Add button/reason selector wired to S2's endpoint; if endpoint isn't available, show no fake “submitted” success.
- [ ] **Error/empty review (2h):** Check long suspect replies, empty source excerpts, disabled input after cap, long application answers, and small screens.
- **Nov 20 hand-in:** One demo of updated feedback and 3-item short before/after UX notes. **Accepted when:** no confusing silent failure in your screens.

### 6 - Nov 22-28 | Accessibility and milestone 3 (~6h)
- [ ] **Keyboard (2h):** Navigate all steps via Tab/Shift+Tab, Enter and Escape; focus should move to opened drawer/modal and return on close.
- [ ] **Accessibility (2h):** Confirm labels, focus outline, contrast, announced errors and available touch targets. Run axe/Lighthouse if installed; document any unverified criteria rather than asserting full WCAG compliance.
- [ ] **Polish + usability (2h):** Observe around **two** volunteer sessions using S3's shared script, send anonymous notes immediately, and fix the highest-impact confusion that fits the remaining time. Check mobile ~375px and desktop ~1280px.
- **Nov 25 hand-in:** Keyboard test notes and responsive screenshots. **Nov 26-28 freeze.**
- **Nov 28 M3:** Stable live interface at deployed URL, no major usability blocker. **Accepted when:** a student unfamiliar with the app can finish without developer coaching.

### 7 - Nov 29-Dec 5 | Usability-driven revision (~3-5h)
- [ ] Apply **one or two improvements** requested by HCI findings (e.g., clearer suspect distinction or counter text).
- [ ] Re-run the complete round and capture a before/after image or short notes.
- [ ] If an observation session had to be rescheduled, complete it now and update S3's report transparently; otherwise focus on the already-collected findings.
- **Dec 4 hand-in:** UI refinement PR + actual observation summary. No cosmetic redesign.

### 8 - Dec 6-12 | Report and demo materials (~3-5h)
- [ ] Deliver final user journey diagram, screenshot sequence, accessibility checklist and explanation of design changes.
- [ ] Contribute **1-2 presentation slides** about user interaction and HCI design rationale.
- [ ] Run a final desktop/mobile UI regression and list known remaining limitations.
- **Dec 11 hand-in:** Your slide material/report subsection and final screenshot sequence.

### 9 - Dec 13-19 | Protected final buffer (~2-3h)
- [ ] Rehearse your part of the demo on **Dec 16** and **Dec 18**; test the offline/fixed-case backup.
- [ ] Fix only critical UI errors. No new libraries or redesign.
- **Dec 19:** Present the user's investigation experience confidently.

## Your must-pass scenarios

| Test | Expected result |
|---|---|
| Start fresh round | Two suspects, correct concept title, 3 remaining |
| Ask 1 question | Reply shown, 2 remaining, typing/loading clear |
| Ask 4th question | UI blocks it; backend rejects even if UI bypassed |
| Diagnose early | Submission works with 0-2 questions |
| Open citation | Correct source passage and page are visible |
| Wrong answer | Useful feedback, separate application outcome |
| Refresh after submission | Saved result displayed, no surprise reset |
| Small screen / keyboard | No inaccessible input, missing CTA, or trapped focus |

## Dependencies and escalation

- **Oct 25:** S3 provides first verified public fixture; private answer key remains server-side.
- **Nov 6:** S2 provides GET/start round response plus auth approach.
- **Nov 11:** S2 and S3 provide working ask/submit endpoints and grading.
- If a dependency is late, continue with the contract-compliant mock adapter and mark live behavior blocked. **Don't make up a response schema or leak the grading rubric to keep moving.**

## Hand-in format (one per week)

`PR/branch link` + 2-4 lines (`completed`, `tested`, `blocked`, `next`) + **one screenshot** for UI changes. A video is only useful for M1/M2/final rehearsals, not for every small task. Review request to S2; involve S3 when feedback/citations change.
