# Review: P1 Generator (T1.1–T1.4)

- Branch: `t3/readme-generator-p1` (worktree `t3-0bfa76a5-…`), 4 commits on `main`
  (8e6785f, 2df6fee, 111e176, 15675d9). Reviewed with `git diff main..HEAD`.
- Reviewer: qa-reviewer, 2026-12-16
- **Verdict: merge after fixes.** No blockers. Two should-fix items (non-atomic write, the
  status meaning change needs a user decision), plus nits.

## Verification performed

| Check | Command / method | Result |
|---|---|---|
| Unit tests (3.14 system) | `python3 -m unittest discover -s tests -v` | 25 tests, OK |
| Unit tests (3.12) | uv cpython 3.12.14 `-m unittest discover -s tests` | 25 tests, OK |
| Mandatory test names | compared against plan T1.1–T1.4 | all 22 present, plus 3 extras (`test_real_projects_json_is_valid`, `test_splice_out_of_order_markers_raises`, `test_cli_retries_5xx_twice`); each asserts real behaviour |
| stdlib only | grep imports | stdlib only (`argparse json os sys time urllib dataclasses pathlib typing collections.abc`); tests use `typing.Self` (3.11+, fine on 3.12) |
| Offline fixture vs committed README | `update_readme.py --offline tests/fixtures/repos.json --check --readme <copy>` | exit 0 (no change) |
| Online run (unauthenticated, temp copy) | `env -u GITHUB_TOKEN python3 scripts/update_readme.py --readme <copy>` | exit 0; output **byte-identical** to the branch's committed README. All 8 "building" repos exist publicly. vs `main`: only the 7 status cells change, `planning / in progress` → `planning` (hostpulse stays `released v0.1.0`). DoD diff satisfied. |
| Error paths (mocked `urlopen`, probe script) | repo 404, 403, 500 x3, TimeoutError, socket.timeout, bad JSON, JSON list, bad config | all exit 2, README unchanged; 500 tried 3 times (1 + 2 retries); 403/404/timeout not retried; release 404 → no release (covered by test) |
| Token redaction | env token in URLError reason; repr-only exception | stderr shows `***`; repr never printed; no traceback printed |
| Write failure | patched `Path.write_text` to write 5 bytes then raise OSError | exit 2 **but README left truncated** (`'h\n<!-'`) → see S1 |
| Privacy | `git log -p main..HEAD` grep for home paths, emails, phones, `ghp_`/`github_pat_`, secrets | clean. Author/committer `nadarallen@users.noreply.github.com`. Only token-like string is the fake test token `ghp_super_secret_test_token_12345` (expected). |
| projects.json pitches vs `git show main:README.md` | manual compare | building pitches identical to the old table rows (same order). Shipped pitches are condensed from "Existing work" and add no new claims (they drop "Team project", "four-person team", "my"); shipped entries are not rendered in P1 anyway. |

UNVERIFIED: behaviour inside GitHub Actions (P2 not built); authenticated online run (not done by
design); real network timeout (simulated by mock only).

## Findings

### Blockers
None.

### Should-fix

**S1. README write is not atomic — a failed write leaves a truncated README.**
`scripts/update_readme.py:355-356` writes with `readme_path.write_text(...)` directly.
Scenario: disk full / process killed / OSError mid-write → exit 2 but README.md is partially
written (reproduced: content became `'h\n<!-'`). Violates NFR-6 "on any error leave README untouched".
Fix: write to `readme_path.with_suffix(".md.tmp")` in the same directory (or `tempfile.NamedTemporaryFile(dir=...)`),
flush+fsync, then `os.replace(tmp, readme_path)`; clean up tmp on failure.
Proposed failing test (`tests/test_cli.py`):
```python
def test_cli_write_failure_leaves_readme_untouched(self):
    config_path, fixture_path, readme_path = self._make_workspace()
    original = readme_path.read_text(encoding="utf-8")

    def partial(self_, data, *a, **k):
        with open(self_, "w", encoding="utf-8") as fh:
            fh.write(data[:5])
        raise OSError("disk full")

    with mock.patch.object(Path, "write_text", partial):
        rc = update_readme.main(
            [
                "--offline",
                str(fixture_path),
                "--readme",
                str(readme_path),
                "--config",
                str(config_path),
            ]
        )
    self.assertEqual(rc, 2)
    self.assertEqual(readme_path.read_text(encoding="utf-8"), original)
```
(Adapt the patch target to whatever the fixed writer uses, e.g. patch `os.replace` to raise.)

**S2. The committed README changes public meaning: 7 projects go from "planning / in progress" to "planning".**
`README.md:27-33` (commit 15675d9). This is what the generator honestly produces today (none of the
repos has a `status-in-progress` topic; verified online), so the code is correct. But it is a
user-visible content change on a public profile, and any repo with real work in it is now
shown as only "planning". Decision for the user (see below): add `status-in-progress` topics to
the repos that are being worked on before merge, or accept "planning".

### Nits

- **N1. `splice` rewrites bytes outside the markers.** `scripts/update_readme.py:228`
  `result.rstrip("\n") + "\n"` adds a newline to a README without one and collapses multiple
  trailing newlines. Also, `read_text` with universal newlines (`:342`) turns a CRLF README into LF on
  write. Current README is LF with one trailing newline, so no effect today; "byte-identical on
  unchanged input" holds for the real file (verified with `--check` → 0). Failing test:
  `r = "a\n<!-- projects:start -->\nX\n<!-- projects:end -->"; assert splice(r, "X") == r`.
- **N2. `repo` is not validated as a GitHub name.** `:73-78`, used raw in URL at `:281`.
  `"repo": "../../users/x"` is accepted and requests `https://api.github.com/repos/nadarallen/../../users/x`
  (with the token if set). Config is owner-controlled, so low risk. Fix: require
  `re.fullmatch(r"[A-Za-z0-9._-]+", repo)`. Failing test: `load_config` with that repo should raise ValueError.
- **N3. Demo URL is not escaped in the table.** `:198` — `"demo": "https://x.com/a|b)c"` renders
  `([Demo](https://x.com/a|b)c))`, which breaks the row and the link. Escape `|` and percent-encode `)`
  or reject such URLs in `_validate_demo`.
- **N4. Unknown config keys are silently accepted** (`:69-97`), so a typo like `"dmeo"` silently drops a demo.
  Consider rejecting keys outside `{repo, pitch, stack, section, demo}`.
- **N5. `Authorization` header is forwarded across redirects.** urllib's `redirect_request` copies all
  headers except Content-* (verified in 3.12 `urllib/request.py:675-677`). GitHub API redirects stay on
  api.github.com, and the Actions token is short-lived and read-only, so low risk. Optional: a redirect
  handler that drops Authorization when the host changes.
- **N6. `derive_status` prefixes `v` to any tag** (`:134`): tag `release-1` → `released vrelease-1`.
  Fine for semver tags; consider only prefixing when the tag starts with a digit.
- **N7. If `str(exc)` itself raises, `main` crashes with a traceback and exit 1** (`:359`), which in `--check`
  mode means "would change". Contrived (needs a malformed exception); fix with a fallback
  `except Exception: msg = type(exc).__name__`.
- **N8. `tests/fixtures/repos.json` is not used by any test.** The CLI tests build their own inline
  fixture. Suggest a golden test: `--offline tests/fixtures/repos.json --check --readme README.md --config projects.json`
  returns 0, which keeps projects.json, fixture and README in sync.
- **N9. Test cleanup lambda in `tests/test_cli.py:42-44`** relies on `[...] and rmdir()`; if the
  directory is empty the rmdir is skipped. Use `shutil.rmtree` / `TemporaryDirectory`.
- **N10. `.gitignore` lacks `__pycache__/`.** Running tests creates `scripts/__pycache__/` and
  `tests/__pycache__/` as untracked files; a later `git add -A` (or a P2 workflow that adds broadly) could commit them.

## P2 compatibility
- `python3 scripts/update_readme.py` from repo root works with default `--readme README.md --config projects.json`;
  `scripts/__init__.py` does not interfere with direct script execution (verified).
- Exit codes: 0 success, 2 any error (argparse usage errors also exit 2). The workflow should fail on
  non-zero exit, then use `git diff --quiet README.md` to decide whether to commit. Fine.
- 16 API calls per run (8 repos x 2); unauthenticated limit is 60/h, so Actions should pass GITHUB_TOKEN (planned).
- S1 matters more under Actions (runner cancellation mid-write), but the workflow would not commit a
  failed run if it checks the exit code first.

## Decisions needed
1. S2: Should repos that are actively being built get the `status-in-progress` topic before this
   README change is merged (otherwise the public profile shows all 7 as "planning")?
