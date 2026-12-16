# Tasks & Project State — nadarallen

_Owner: coordinator. Read this first in every session. Detail goes in linked files; keep this one short._

## Handoff
- **Goal right now:** make the GitHub profile a strong, honest landing page before the user resumes job applications. **Priority: high.**
- **Last verified state (2026-12-16):** the profile README exists and is public. It lists 8 portfolio repos as "planning / in progress" (T0.1 fixed: hostpulse shows released v0.1.0) and 4 shipped repos. Planning docs are committed (`docs/plans/IMPLEMENTATION_PLAN.md`, P0–P5, 11 tasks).
- **Next action (HOLD, 2026-12-16):** P1 merged and pushed (e923919; user accepted plain "planning" statuses). T0.2 and P2 were delegated in parallel; both failed on the Antigravity quota with no changes, and their worktrees were removed. HOLD on the user's instruction: no delegate_task and no push until an explicit RESUME (quota resets about 13:46 IST). On RESUME: re-delegate T0.2 and P2 with the same briefs, run qa-reviewer on P2, push T0.2 only once buymeacoffee.com/allensalmo returns 200 (404 so far). Then P4 → P5.
- **Blockers:** T0.2 push is gated on `https://buymeacoffee.com/allensalmo` returning HTTP 200 (404 on 2026-12-16); T0.2 is delegated after P1 merges because both own README.md. P3 needs only the user's ticks in the private facts file.
- **Decisions answered (2026-12-16):** D1 = LinkedIn + `allensalmo@outlook.com` (no phone). D3 = "Allen Salmo" in the README header; the user renames the GitHub account manually (goes in P5's MANUAL_STEPS.md). D5 = BMC username `allensalmo`.

## Board
| ID | Task | Owner role | Owned paths | Status | Branch / result |
|---|---|---|---|---|---|
| T-001 | Requirements, brief and implementation plan | coordinator | docs/ | done | planning commit |
| P0 | Quick fixes (hostpulse status, markers) + Buy me a coffee link (T0.2, blocked on D5 username) | Antigravity | README.md, .github/FUNDING.yml | T0.1 done; T0.2 queued after P1 (push gated on BMC page 200) | 0fdb689 |
| P1 | Generator script + tests | Antigravity | scripts/, tests/, projects.json, README.md | done | 1712c39; review docs/progress/reviews/p1-generator.md |
| P2 | Scheduled Action | Antigravity | .github/workflows/, tests/ | todo | — |
| P3 | Content redesign | Antigravity | README.md, scripts/, tests/ | blocked (facts file ticks) | — |
| P4 | Repo hygiene report (read-only) | Antigravity; applying it is coordinator + user | scripts/, docs/repo-hygiene.md, tests/ | todo | — |
| P5 | Manual steps checklist | Antigravity | docs/MANUAL_STEPS.md | todo | — |

Status values: todo · in progress · review · done · blocked · pending user approval

## Done
| ID | Task | Result |
|---|---|---|
| T-001 | Planning | 2026-12-16 |
| P0 T0.1 | hostpulse status + markers | 2026-12-16, 0fdb689 |
| P1 | Generator + 29 tests, QA merge-after-fixes, fixes applied | 2026-12-16, 1712c39 |
