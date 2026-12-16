# Implementation plan: nadarallen (GitHub profile README)

The build handoff for Google Antigravity. Work **milestone by milestone, task by task, in order**. Requirements are in [REQUIREMENTS.md](../REQUIREMENTS.md) and the brief is in [PROJECT_BRIEF.md](../PROJECT_BRIEF.md).
**Priority: high.** Do this before other portfolio work when the coordinator has to choose.

## Conventions

- **ACCEPT** means all of these pass from the repo root:
  ```sh
  python3 -m unittest discover -s tests -v
  uvx ruff check . && uvx ruff format --check .
  python3 scripts/update_readme.py --offline tests/fixtures/repos.json --check
  go run github.com/rhysd/actionlint/cmd/actionlint@v1.7.7   # once .github/workflows exists
  ```
- Python 3.12, **stdlib only** (`urllib.request`, `json`, `argparse`, `datetime`, `re`). No `requirements.txt`. Tests use `unittest` and never touch the network. Fixtures in `tests/fixtures/` hold API-shaped JSON for fictional or public repos.
- Every task lists the unit tests to write, with mandatory names. "Asserts" gives the minimum assertion.
- **Definition of done (every task):**
  - ACCEPT passes and the named tests exist and pass.
  - No fact appears in `README.md` unless it is already in the current README, comes from a public repo or release, or is confirmed in the user's private facts file (milestone P3).
  - No phone number, local path or secret anywhere (`grep -rnE "/home/|\+91|BEGIN .*KEY"` is clean).
  - The checklist box below is ticked in the same commit.
- One Conventional Commit per task, for example `feat(generator): P1.2 render project table`. Never push. The coordinator asks the user before every push, because the profile is public.
- The private files `~/.config/jobagent/career/*` are **never** copied into the repo, and never quoted in commits or tests.

## Progress checklist

- [x] **P0 Quick fixes**: [x] T0.1 [x] T0.2
- [x] **P1 Generator**: [x] T1.1 [x] T1.2 [x] T1.3 [x] T1.4
- [x] **P2 Automation**: [x] T2.1
- [ ] **P3 Content redesign** (blocked until the user confirms the facts file): [ ] T3.1 [ ] T3.2
- [ ] **P4 Repo hygiene report**: [ ] T4.1
- [ ] **P5 Manual steps checklist**: [ ] T5.1

6 milestones (P0–P5), 11 tasks.

---

## P0: Quick fixes (do first; small and visible)

### T0.1 Correct the hostpulse status and stale wording
- **Files:** `README.md`.
- **Change:**
  - In the projects table, the hostpulse row's Status becomes `released v0.1.0`, linked to `https://github.com/nadarallen/hostpulse/releases/tag/v0.1.0`. Verify that the tag exists with `gh release view v0.1.0 -R nadarallen/hostpulse`. If it doesn't, stop and report.
  - The heading "Projects (planning / in progress)" becomes "Projects".
  - The intro sentence changes to say that the projects are built in the open and each README says what works.
  - Replace the markers `<!-- portfolio-new -->` and `<!-- /portfolio-new -->` with `<!-- projects:start -->` and `<!-- projects:end -->` (the generator uses these in P1).
- **Tests:** none (content only). ACCEPT's unittest step may report 0 tests until P1.
- **DoD:** the rendered README shows hostpulse as released; nothing else changes meaning.

### T0.2 "Buy me a coffee" link (FR-11) (BLOCKED until the user gives the username, D5)
- **Files:** `README.md` (header area, outside the generated markers), `.github/FUNDING.yml`.
- **Change:**
  - Add one static badge under the header links: `[![Buy me a coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-support-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/<username>)`, with alt text.
  - Add `.github/FUNDING.yml` containing `buy_me_a_coffee: <username>`.
  - No embedded third-party script or iframe (GitHub strips them anyway).
- **Tests:** once P1 exists, `tests/test_readme_content.py::test_coffee_link_is_https_and_single` (exactly one buymeacoffee.com link, `https://`). Before that, the coordinator checks it by hand.
- **DoD:** the link opens the user's real BMC page (HTTP 200). FUNDING.yml is valid YAML with that one key.

## P1: Generator

### T1.1 Config and repo model
- **Files:** `projects.json`, `scripts/update_readme.py` (module skeleton), `tests/test_config.py`.
- **`projects.json`:** an ordered list of `{"repo": "hostpulse", "pitch": "...", "stack": "Go", "demo": null}`. The pitch overrides the GitHub description when it's set. Seed it from the current README table rows (same text and order), then add the "Existing work" repos (Text_Distance_Rust, My-Blog, tea-social-mern, Etamax2026) with `"section": "shipped"`. The rest get `"section": "building"`.
- **Code:** `@dataclass(frozen=True) class ProjectConfig`, and `load_config(path) -> list[ProjectConfig]`, which validates: unique repos, non-empty pitch, section ∈ {shipped, building}, and demo is `None` or an `https://` URL.
- **Tests:**
  - `test_load_config_preserves_order`
  - `test_load_config_rejects_duplicate_repo`
  - `test_load_config_rejects_empty_pitch`
  - `test_load_config_rejects_non_https_demo`
  - `test_load_config_rejects_unknown_section`

### T1.2 Status derivation and table rendering
- **Files:** `scripts/update_readme.py`, `tests/test_render.py`.
- **Code:**
  - `derive_status(repo_json, latest_release_json | None) -> str`. It returns `released vX.Y.Z` when a non-draft, non-prerelease release exists. Otherwise it uses a `status-in-progress` or `status-planning` topic. Otherwise `in progress` when the repo has a detected language. Otherwise `planning`.
  - `render_section(section, configs, repo_data) -> str` returns a Markdown table: Project (link) | What it does | Stack | Status, plus a Demo link when set.
  - Escape `|` in text. Sorting follows config order. Never include stars, followers or counts.
- **Tests:**
  - `test_status_release_wins_over_topic`
  - `test_status_ignores_draft_and_prerelease`
  - `test_status_from_topic_in_progress`
  - `test_status_default_planning`
  - `test_render_links_and_escapes_pipes`
  - `test_render_includes_demo_only_when_set`
  - `test_render_is_deterministic` (same input → identical string)

### T1.3 README splice
- **Files:** `scripts/update_readme.py`, `tests/test_splice.py`.
- **Code:** `splice(readme_text, generated) -> str`. It replaces only the content between `<!-- projects:start -->` and `<!-- projects:end -->`. It raises `ValueError` if the markers are missing, duplicated or out of order.
- **Tests:**
  - `test_splice_replaces_only_between_markers`
  - `test_splice_idempotent`
  - `test_splice_missing_marker_raises`
  - `test_splice_duplicate_marker_raises`
  - `test_splice_preserves_trailing_newline`

### T1.4 CLI and GitHub API client
- **Files:** `scripts/update_readme.py`, `tests/test_cli.py`, `tests/fixtures/repos.json`.
- **CLI:** `update_readme.py [--offline FIXTURE] [--check] [--readme README.md] [--config projects.json]`.
  - Online mode uses `GET /repos/nadarallen/{repo}` and `GET /repos/nadarallen/{repo}/releases/latest` (404 means no release). It sends the `Authorization: Bearer $GITHUB_TOKEN` header when the env var is set, plus `X-GitHub-Api-Version: 2022-11-28`, a 10 s timeout and 2 retries on 5xx.
  - `--check` exits 1 if the README would change, and writes nothing.
  - On any error it exits 2 and leaves the README untouched (NFR-6). The token is never printed.
- **Tests:**
  - `test_cli_offline_writes_expected_readme` (uses a temp copy)
  - `test_cli_check_mode_exit_codes` (0 when unchanged, 1 when changed)
  - `test_cli_api_error_leaves_readme_untouched` (patch `urlopen` to raise)
  - `test_cli_release_404_means_no_release`
  - `test_cli_never_logs_token` (env token set, capture stdout and stderr)
- **DoD:** after a real online run against the public API, the generated section matches the current README (only the statuses may differ). Paste the diff in the report.

## P2: Automation

### T2.1 Scheduled workflow
- **Files:** `.github/workflows/update-readme.yml`.
- **Behaviour:**
  - Triggers: `schedule` (daily, 02:30 UTC), `workflow_dispatch`, and `push` to `main` when `projects.json` or `scripts/**` changes.
  - Steps: `permissions: contents: write`; `concurrency: update-readme`; `timeout-minutes: 5`; `actions/checkout` and `actions/setup-python` pinned to full commit SHAs (comment the version). Then run the unit tests, run the generator online with `GITHUB_TOKEN`, and commit as `github-actions[bot]` with the message `chore: refresh project statuses`, only if `git diff --quiet README.md` fails.
- **Tests:** actionlint is clean, plus `tests/test_workflow.py`:
  - `test_workflow_actions_pinned_to_sha` (regex: every `uses:` has `@<40 hex>`)
  - `test_workflow_permissions_minimal`
- **DoD:** the coordinator triggers one `workflow_dispatch` run after the user approves the push, and confirms it ends green with no commit (nothing changed) or exactly one README commit.

## P3: Content redesign (BLOCKED until the user confirms `~/.config/jobagent/career/github-profile-facts.md`)

### T3.1 Header, looking-for, highlights
- **Files:** `README.md` (outside the generated markers).
- **Content, in order:**
  1. `# Hi, I'm <name per D3>` and a one-line pitch.
  2. A short "What I'm looking for" line: remote backend, full-stack or security roles and internships, graduating May 2027.
  3. Links: LinkedIn and GitHub, plus email only per D1.
  4. "Highlights": 3–5 bullets, **copied word for word from the confirmed lines** of the facts file (internships, leadership, CTF results, the Etamax numbers if confirmed).
  5. Tech stack as a compact badge row (shields.io static badges, `alt` text on each) or a plain list. Only skills that a repo or a confirmed fact backs.
- **Tests:** `tests/test_readme_content.py`:
  - `test_readme_has_no_phone_or_local_paths`
  - `test_all_images_have_alt_text`
  - `test_readme_line_budget` (≤ 120 lines)
  - `test_markers_present_once`
- **DoD:** every highlight bullet maps to a confirmed fact (list the mapping in the report). Rendered check in light and dark theme by the coordinator.

### T3.2 Featured layout
- **Files:** `README.md`, `scripts/update_readme.py` (renders two sections, "Shipped" and "Building now", inside the markers), tests in `tests/test_render.py`:
  - `test_render_two_sections_order`
  - `test_shipped_section_omits_status_column`
- **DoD:** Etamax2026, Text_Distance_Rust, My-Blog and Tea appear under "Shipped". The portfolio repos appear under "Building now" with live statuses.

## P4: Repo hygiene report

### T4.1 Report (no changes to any repo)
- **Files:** `scripts/repo_audit.py` (stdlib, read-only API), `docs/repo-hygiene.md` (generated), `tests/test_repo_audit.py`.
- **Report:** one row per public repo (forks marked): description, topics, licence, last push, pinned?, plus a proposed action (`describe: "..."`, `add topics`, `add LICENSE (MIT?)`, `archive`, `make private`, `keep`). Proposals come from the private audit's §1.3 items 3 and 12, but the report must not quote it. Fork repos are proposed for unpinning only.
- **Tests:**
  - `test_audit_marks_forks`
  - `test_audit_flags_missing_description_and_license`
  - `test_audit_is_read_only` (the client only issues GET requests)
- **DoD:** the report exists. Applying anything is a **coordinator** step done with `gh`, item by item, after the user approves each row (D4). Antigravity never edits other repos.

## P5: Manual steps checklist

### T5.1 `docs/MANUAL_STEPS.md`
- Covers things the user does in the GitHub UI, because GitHub has no API for them:
  - Pin 6 repos. Proposed: hostpulse, Etamax2026, Text_Distance_Rust, My-Blog, tea-social-mern, and websec-audit or pinhttpx once released.
  - Unpin the two forks and Fest-OC-Attendence-App.
  - Optional display-name change (D3), bio, location and website fields.
  - Turn on "Show private contributions" if wanted.
- Each step has where to click and why.
- **Tests:** none. The DoD is the coordinator's review.

---

## Decisions (see REQUIREMENTS.md)
D1 email on the profile · D2 stats widgets (default no) · D3 display name · D4 per-repo hygiene actions · D5 Buy Me a Coffee username. P3 also waits for the user to confirm the private facts file.
