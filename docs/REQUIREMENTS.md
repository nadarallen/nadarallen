# Requirements: nadarallen

_Owner: coordinator. IDs are stable. Never drop a requirement during compaction. Change one only with the user's approval, and log the change below._

## Functional
| ID | Requirement | Priority | Source |
|---|---|---|---|
| FR-1 | Above the fold: name, a one-line pitch, what I'm looking for (remote backend / full-stack / security roles and internships), and links (LinkedIn, GitHub repos, and contact per D1). | must | user 2026-12-16 |
| FR-2 | Featured projects: up to 6 cards or rows, each with a one-line outcome, stack, and a link (plus a live demo link where one exists and returns HTTP 200). | must | user; private audit §1.3 |
| FR-3 | Honest status for every listed project. The status (`planning`, `in progress`, `released vX.Y.Z`) comes from data (latest GitHub release, or a `status-*` topic), never typed by hand. hostpulse must show `released v0.1.0` now. | must | audit 2026-12-16 |
| FR-4 | A generator (`scripts/update_readme.py`) rewrites only the text between `<!-- projects:start -->` and `<!-- projects:end -->`, from `projects.json` (which repos, order, pitch overrides) plus the GitHub REST API. It is idempotent: an unchanged input gives a byte-identical README. | must | design |
| FR-5 | A scheduled GitHub Action (daily, plus `workflow_dispatch`) runs the generator and commits only when the README changed. It uses `GITHUB_TOKEN` only; no personal token. | must | design |
| FR-6 | Highlights: internships, leadership, CTF results and certifications, using only lines the user confirmed in the private facts file. | must | resume |
| FR-7 | Tech stack as static shields.io badges or a plain list, limited to skills that a public repo or the resume backs. | should | private audit |
| FR-8 | A repo-hygiene report (`docs/repo-hygiene.md`): for each public repo, the current description, topics and licence, and the proposed change or archive. Apply nothing without the user's per-item approval. | should | private audit §1.3 items 3, 12 |
| FR-9 | A manual checklist for the user (`docs/MANUAL_STEPS.md`): which 6 repos to pin and which to unpin, the profile bio, location and website fields, and an optional display-name change. | should | private audit §1.3 item 2 |
| FR-11 | A "Buy me a coffee" link: a small badge in the README header area linking to the user's Buy Me a Coffee page, plus `.github/FUNDING.yml` (`buy_me_a_coffee: <username>`) so GitHub shows a Sponsor button. Needs the username (D5). | should | user 2026-12-16 |
| FR-10 | An "open source" line linking merged upstream PRs, added only once one is merged. No placeholder. | could | private audit Part 2 |

## Non-functional
| ID | Requirement | Target | Source |
|---|---|---|---|
| NFR-1 | Truthfulness: no claim without a source (resume line, repo, release or merged PR). Unconfirmed facts stay out. | 100 % | user rule: never fabricate |
| NFR-2 | Privacy: no phone number, no home address; email only per D1. No local paths. | grep-clean | user |
| NFR-3 | Readable on mobile and in both GitHub themes; every image has alt text; README under about 120 rendered lines. | manual check | design |
| NFR-4 | Free and low-maintenance: stdlib Python, GitHub Actions free minutes, no external widget services by default (D2). | zero cost | user: free tier only |
| NFR-5 | Action hardening: `permissions: contents: write` only, actions pinned to full commit SHAs, `concurrency` group, timeout 5 min, no `pull_request_target`. | actionlint clean | security |
| NFR-6 | The generator handles API failure safely: on any error it exits non-zero and leaves the README untouched. | unit-tested | design |

## Open questions (decisions for the user)
- **D1:** Contact email on the profile? Options: none (LinkedIn only), or the application email from the resume. Default: none until answered.
- **D2:** Stats widgets (for example github-readme-stats)? Default: no. With 0 stars and few followers they look weak, and they load from third-party servers.
- **D3:** Change the GitHub display name from "Salmo.dev" to "Allen Nadar" to match the resume and LinkedIn? This is a manual setting. Default: leave it to the user.
- **D5:** The Buy Me a Coffee username (the user creates the free account at buymeacoffee.com). Before relying on it, check that BMC can pay out to an Indian bank account or PayPal [VERIFY]. If it can't, GitHub Sponsors or Ko-fi are the free alternatives. Default: blocked until the username is given.
- **D4:** Which old repos to archive, make private, or describe? Decided per item from the FR-8 report.

## Change log
- 2026-12-16: project created and requirements written (coordinator).
