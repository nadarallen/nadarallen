# Tasks & Project State — nadarallen

_Owner: coordinator. Read this first in every session. Detail goes in linked files; keep this one short._

## Handoff
- **Goal right now:** make the GitHub profile a strong, honest landing page before the user resumes job applications. **Priority: high.**
- **Last verified state (2026-12-16):** T0.2 (c92ce28) and P2 (3f4a7c7) merged and pushed; QA on P2 was merge-after-fixes, fixes applied (docs/progress/reviews/p2-workflow.md); 35 tests, ruff and actionlint clean. Action run 49785816395 green; its bot commit 4a6973e marks websec-audit, pinhttpx and ratelimitd `in progress`.
- **Next action (HOLD):** Antigravity five-hour quota at 1%, resets 2026-12-16 18:44 IST (13:14 UTC); weekly 41%, shared by 5 projects. After the reset delegate one at a time, in this order: T3.0, T3.2, T6.1, T6.2, T6.3, T4.1, T5.1 (plan checked against the live repos 2026-12-16). Open decisions for the user: D6, D7 (REQUIREMENTS.md). P5 must include: account rename to "Allen Salmo" (Settings, Public profile, Name); enable the repo's Sponsorships feature so FUNDING.yml shows a Sponsor button; GitHub may disable scheduled workflows after 60 days without repo activity.
- **Blockers:** Antigravity quota (above). P3 waits for the user's ticks in the private facts file. Pull before pushing: the Action commits to main.
- **Decisions answered (2026-12-16):** D1 = LinkedIn + `allensalmo@outlook.com` (no phone). D3 = "Allen Salmo" in the README header; the user renames the GitHub account manually (goes in P5's MANUAL_STEPS.md). D5 = BMC username `allensalmo`.

## Board
| ID | Task | Owner role | Owned paths | Status | Branch / result |
|---|---|---|---|---|---|
| T-001 | Requirements, brief and implementation plan | coordinator | docs/ | done | planning commit |
| P0 | Quick fixes (hostpulse status, markers) + Buy me a coffee link (T0.2, blocked on D5 username) | Antigravity | README.md, .github/FUNDING.yml | done | c92ce28 |
| P1 | Generator script + tests | Antigravity | scripts/, tests/, projects.json, README.md | done | 1712c39; review docs/progress/reviews/p1-generator.md |
| P2 | Scheduled Action | Antigravity | .github/workflows/, tests/ | done | 3f4a7c7; review docs/progress/reviews/p2-workflow.md |
| T3.0 | Header name, email, content tests | Antigravity | README.md, tests/ | todo (next) | — |
| T3.2 | Shipped / Building layout, demo links, team credits | Antigravity | README.md, projects.json, scripts/, tests/ | todo | — |
| T3.1 | Highlights and stack badges | Antigravity | README.md, tests/ | blocked (facts file ticks) | — |
| T6.1 | CI workflow | Antigravity | .github/workflows/ci.yml, tests/ | todo | — |
| T6.2 | Test gaps from reviews | Antigravity | tests/, scripts/ docstring | todo | — |
| T6.3 | Generator and workflow nits | Antigravity | scripts/, .github/workflows/, tests/ | todo | — |
| P4 | Repo hygiene report (read-only) | Antigravity; applying it is coordinator + user | scripts/, docs/repo-hygiene.md, tests/ | todo | — |
| P5 | Manual steps checklist | Antigravity | docs/MANUAL_STEPS.md | todo | — |

Status values: todo · in progress · review · done · blocked · pending user approval

## Done
| ID | Task | Result |
|---|---|---|
| T-001 | Planning | 2026-12-16 |
| P0 T0.1 | hostpulse status + markers | 2026-12-16, 0fdb689 |
| P1 | Generator + 29 tests, QA merge-after-fixes, fixes applied | 2026-12-16, 1712c39 |
| P0 T0.2 | Buy me a coffee link + FUNDING.yml | 2026-12-16, c92ce28 |
| P2 | Scheduled Action + code-based `in progress` status | 2026-12-16, 3f4a7c7 |
