# Tasks & Project State — nadarallen

_Owner: coordinator. Read this first in every session. Detail goes in linked files; keep this one short._

## Handoff
- **Goal right now:** make the GitHub profile a strong, honest landing page before the user resumes job applications. **Priority: high.**
- **Last verified state (2026-12-16):** the profile README exists and is public. It lists 8 portfolio repos as "planning / in progress" (hostpulse is actually released v0.1.0) and 4 shipped repos. Planning docs are committed (`docs/plans/IMPLEMENTATION_PLAN.md`, P0–P5, 11 tasks).
- **Next action:** delegate P0 + P1 to Antigravity, one milestone at a time. In parallel, the user reviews the private facts draft (`~/.config/jobagent/career/github-profile-facts.md`), which unblocks P3.
- **Blockers:** T0.2 needs the Buy Me a Coffee username (D5). P3 needs the user's confirmation of the facts file and D1 (email) and D3 (display name).

## Board
| ID | Task | Owner role | Owned paths | Status | Branch / result |
|---|---|---|---|---|---|
| T-001 | Requirements, brief and implementation plan | coordinator | docs/ | done | planning commit |
| P0 | Quick fixes (hostpulse status, markers) + Buy me a coffee link (T0.2, blocked on D5 username) | Antigravity | README.md, .github/FUNDING.yml | todo | — |
| P1 | Generator script + tests | Antigravity | scripts/, tests/, projects.json, README.md | todo | — |
| P2 | Scheduled Action | Antigravity | .github/workflows/, tests/ | todo | — |
| P3 | Content redesign | Antigravity | README.md, scripts/, tests/ | blocked (facts, D1, D3) | — |
| P4 | Repo hygiene report (read-only) | Antigravity; applying it is coordinator + user | scripts/, docs/repo-hygiene.md, tests/ | todo | — |
| P5 | Manual steps checklist | Antigravity | docs/MANUAL_STEPS.md | todo | — |

Status values: todo · in progress · review · done · blocked · pending user approval

## Done
| ID | Task | Result |
|---|---|---|
| T-001 | Planning | 2026-12-16 |
