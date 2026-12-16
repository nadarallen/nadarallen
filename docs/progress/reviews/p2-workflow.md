# Review: P2 (T2.1 scheduled workflow) + derive_status language fallback

- Branch: `t3/...ded44c70` worktree, `git diff main..HEAD` (merge-base `c92ce28`)
- Commits reviewed: `5e045c0 fix(generator): report in progress for repos with code`, `3c91cc8 ci: T2.1 scheduled README refresh workflow`
  (the developer report cited `6fc650e` / `2e49bf7`; the branch was rebased onto `c92ce28`, content matches the report)
- Reviewed against: AGENTS.md, docs/plans/IMPLEMENTATION_PLAN.md (Conventions, T1.2, T2.1), docs/REQUIREMENTS.md FR-3
- Date: 2026-12-16

## Verdict

**Merge after fixes.** The workflow is correct and safe: minimal permissions, real SHA pins, no expression
injection, fails closed on API errors. One major finding is documentation and spec drift: the
status rule changed without FR-3 or T1.2 being updated. The other findings are minor hardening.

## Verification (run by the reviewer)

| Check | Result |
|---|---|
| `python3 -m unittest discover -s tests -v` | 35 tests, OK |
| `python3 scripts/update_readme.py --offline tests/fixtures/repos.json --check` | exit 0 |
| `go run github.com/rhysd/actionlint/cmd/actionlint@v1.7.7` | exit 0, no findings |
| `uvx ruff check .` | All checks passed |
| `uvx ruff format --check .` | 1 file fails: `docs/progress/reviews/p1-generator.md:46` (pre-existing, not part of this diff, so ACCEPT is red on main as well) |
| Privacy grep `/home/\|\+91\|BEGIN .*KEY` over tracked files | clean (only the `.git` worktree pointer file, which is untracked metadata, and the rule's own text in the plan) |
| SHA pins via `gh api repos/<action>/git/ref/tags/<tag>` | `actions/checkout` v7.0.1 = `3d3c42e5aac5ba805825da76410c181273ba90b1` (commit), `actions/setup-python` v7.1.0 = `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` (commit). Both match, and both are the current latest releases |
| Online generator run against a scratch copy of README.md (authenticated with gh token) | exit 0. 3 rows change from `planning` to `in progress`: websec-audit (Rust, 24 commits), pinhttpx (Python, 15 commits), ratelimitd (Go, 22 commits). envguard, ragdesk, ctf-arena and pulseboard have `language: null` and stay `planning`. hostpulse stays `released v0.1.0` |

Status honesty: the 3 flipped repos do contain real code (77 to 113 KB per `/languages`), so
"in progress" is accurate today. Repos that are still only scaffolding stay `planning`.

## Findings

### Major

**M1. The status rule changed without updating the spec.** Locations: `scripts/update_readme.py:152-154`,
`docs/REQUIREMENTS.md` FR-3, and `docs/plans/IMPLEMENTATION_PLAN.md` T1.2.
FR-3 says the status comes "from data (latest GitHub release, or a `status-*` topic)". T1.2 says
"Otherwise `planning`". The new language fallback is a reasonable rule, and the live data supports it,
but it contradicts both documents. No decision record exists for it.
- Failure scenario: a future reviewer or agent "fixes" the code back to the spec, or the spec and the
  public README keep disagreeing about what "in progress" means.
- Fix (coordinator-owned docs): amend FR-3 and T1.2 to read "release > status-in-progress >
  status-planning > detected language > planning", and record the user's approval, because this changes
  what the public profile claims.

### Minor

**m1. The offline fixture and the module docstring don't model `language`.** Locations:
`tests/fixtures/repos.json` and the docstring at `scripts/update_readme.py:3-20`.
The `--check` gate passes only because the fixture has no `language` keys, so the offline path never
exercises the new branch end to end. The README on main will show `planning` for 3 repos until the first
workflow run commits the flip. That run is expected and matches the T2.1 DoD of "exactly one README
commit".
- Suggested: add `"language"` to the fixture entries (null for scaffold-only repos) and to the
  docstring. Then either regenerate README.md in the same change, or accept the first bot commit.

**m2. A `workflow_dispatch` run on a non-main ref commits to that ref.** Location:
`.github/workflows/update-readme.yml:6` and `:43-50`.
Dispatching from another branch makes checkout use that branch, and `git push` then pushes the refresh
there. A run from a tag gives a detached HEAD, so the push fails. This is inferred from how
actions/checkout behaves and was not executed.
- Fix: add `if: github.ref == 'refs/heads/main'` on the job, or `with: ref: main` on checkout.

**m3. Push race.** Location: `.github/workflows/update-readme.yml:50`.
`concurrency` only serialises runs of this workflow. If the user pushes to main while the job runs
(roughly one minute), `git push` is rejected as non-fast-forward and the run goes red. No data is lost,
and the next daily run recovers.
- Optional fix: `git pull --rebase origin main && git push`. README.md is bot-owned between the
  markers, so a conflict is unlikely.

**m4. The workflow tests cover only pins and permissions.** Location: `tests/test_workflow.py`.
Nothing asserts the cron `30 2 * * *`, `concurrency`, `timeout-minutes: 5`, the commit-message text, or
the `git diff --quiet README.md` guard, all of which T2.1 requires. `WORKFLOW_PATH` is relative to the
working directory (line 5), so the tests fail when run from outside the repo root.
- Proposed test (currently passes; it guards against regression):
  ```python
  def test_workflow_schedule_and_guards(self) -> None:
      text = WORKFLOW_PATH.read_text(encoding="utf-8")
      self.assertIn('cron: "30 2 * * *"', text)
      self.assertRegex(text, r"(?m)^\s+timeout-minutes:\s*5$")
      self.assertRegex(text, r"(?m)^concurrency:")
      self.assertIn("git diff --quiet README.md", text)
      self.assertIn('git commit -m "chore: refresh project statuses"', text)
  ```
  Also anchor the path: `Path(__file__).resolve().parents[1] / ".github/workflows/update-readme.yml"`.

**m5. The DoD checkbox was not ticked.** Location: `docs/plans/IMPLEMENTATION_PLAN.md:29`.
The conventions require the box to be ticked in the same commit. The plan is likely outside the
developer's owned paths, so the coordinator should tick T2.1 at merge.

### Nit

- **n1.** A `language`-based "in progress" never decays. A repo abandoned with code keeps showing
  "in progress" indefinitely. A later option is to treat `pushed_at` older than N days as `planning`
  (or "paused"). This is a product decision, not a blocker.
- **n2.** `persist-credentials` defaults to true, so the write-scoped token sits in `.git/config` while
  the unit tests and the generator run. That code comes from the same repo, so the risk is acceptable.
  To harden: `persist-credentials: false` plus an explicit authenticated push URL.
- **n3.** Changing the workflow file itself does not trigger a run, because it is not in `paths`. Add
  `.github/workflows/update-readme.yml` if that is wanted.
- **n4.** GitHub disables scheduled workflows in public repos after 60 days without repository
  activity. Bot commits happen only when a status changes, so the schedule may lapse silently. Note
  this in MANUAL_STEPS (P5).
- **n5.** A missing test: a non-string `language` (for example a list or number) should yield
  `planning`. The code handles it via `isinstance`.

## Security review of the workflow (all OK)

- **Permissions:** `contents: write` only, at workflow level. There are no job-level overrides and no
  `write-all`. This is the minimum needed to push.
- **Injection:** no `${{ }}` interpolation inside any `run:` block. The only expression is
  `secrets.GITHUB_TOKEN`, passed through `env`.
- **Triggers:** none of `pull_request_target`, `issue_comment` or any other untrusted-input trigger.
  `push` is limited to `main` plus paths.
- **Loop:** pushes made with `GITHUB_TOKEN` do not trigger new workflow runs, and README.md is not in
  `paths`. No loop.
- **API failure or rate limit:** the generator exits 2 and leaves README untouched (covered by the
  existing `test_cli_api_error_leaves_readme_untouched`). The step fails, so the job goes red and no
  commit is made. One run makes 16 requests, far below the 1000 per hour `GITHUB_TOKEN` limit. 403 and
  429 are not retried, which is acceptable.
- **Token:** never echoed. The existing `test_cli_never_logs_token` covers redaction.
- **GITHUB_TOKEN reading other public repos** (`nadarallen/*`): public metadata and releases can be read
  with any token. This was **not verified inside Actions**. The coordinator's first `workflow_dispatch`
  run confirms it.

## Unverified

- No real Actions run was made: GITHUB_TOKEN cross-repo reads, the bot push, branch protection on main,
  and m2's dispatch-on-other-branch behaviour.
