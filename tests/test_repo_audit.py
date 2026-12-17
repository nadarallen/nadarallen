import io
import json
import os
import tempfile
import unittest
import urllib.error
import urllib.request
from contextlib import redirect_stderr, redirect_stdout
from datetime import UTC, datetime
from email.message import Message
from pathlib import Path
from typing import Self
from unittest import mock

from scripts import repo_audit

FIXTURE_PATH = Path(__file__).resolve().parent / "fixtures" / "repo_audit.json"
FIXED_NOW = datetime(2026, 12, 17, 12, 0, tzinfo=UTC)


class _FakeResponse:
    def __init__(self, payload: object) -> None:
        self._data = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._data

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *args: object) -> None:
        return None


def _row_for(report: str, repo_name: str) -> str:
    prefix = f"| [{repo_name}]("
    for line in report.splitlines():
        if line.startswith(prefix):
            return line
    raise AssertionError(f"Missing row for {repo_name!r} in report:\n{report}")


class TestRepoAudit(unittest.TestCase):
    def test_audit_marks_forks(self) -> None:
        repos, pinned = repo_audit.load_fixture(FIXTURE_PATH)
        report = repo_audit.render_report(repos, pinned, now=FIXED_NOW)

        fork_row = _row_for(report, "forked-sample")
        normal_row = _row_for(report, "alpha-cli")
        self.assertIn("(fork)", fork_row)
        self.assertNotIn("(fork)", normal_row)
        self.assertIn("Nothing is applied without the owner's approval", report)

    def test_audit_flags_missing_description_and_license(self) -> None:
        repos, pinned = repo_audit.load_fixture(FIXTURE_PATH)
        report = repo_audit.render_report(repos, pinned, now=FIXED_NOW)

        row = _row_for(report, "bare-tool")
        self.assertIn('describe: "..."', row)
        self.assertIn("add topics", row)
        self.assertIn("add LICENSE (MIT?)", row)

    def test_audit_is_read_only(self) -> None:
        repos, pinned = repo_audit.load_fixture(FIXTURE_PATH)
        calls: list[tuple[str, str, str]] = []

        def fake_urlopen(
            req: urllib.request.Request, timeout: int = 10
        ) -> _FakeResponse:
            method = req.get_method()
            url = req.full_url
            data = req.data
            body = data.decode("utf-8") if isinstance(data, bytes) else ""
            calls.append((method, url, body))

            if method == "GET" and "/users/nadarallen/repos" in url:
                return _FakeResponse(repos)
            if method == "POST" and url == repo_audit.GITHUB_GRAPHQL_URL:
                parsed = json.loads(body)
                query = parsed.get("query", "")
                self.assertNotRegex(query, r"(?i)\bmutation\b")
                self.assertIn("query", query)
                return _FakeResponse(
                    {
                        "data": {
                            "user": {
                                "pinnedItems": {
                                    "nodes": [
                                        {"name": name} for name in sorted(pinned or ())
                                    ]
                                }
                            }
                        }
                    }
                )
            raise AssertionError(f"Unexpected request: {method} {url}")

        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "hygiene.md"
            with (
                mock.patch.dict(os.environ, {"GITHUB_TOKEN": "ghp_read_only_secret"}),
                mock.patch.object(
                    repo_audit.urllib.request, "urlopen", side_effect=fake_urlopen
                ),
            ):
                rc = repo_audit.main(["--output", str(out_path)])

            self.assertEqual(rc, 0)
            self.assertTrue(out_path.is_file())

        get_calls = [c for c in calls if c[0] == "GET"]
        post_calls = [c for c in calls if c[0] == "POST"]
        other_calls = [c for c in calls if c[0] not in {"GET", "POST"}]
        self.assertEqual(other_calls, [])
        self.assertGreaterEqual(len(get_calls), 1)
        self.assertEqual(len(post_calls), 1)
        self.assertEqual(post_calls[0][1], repo_audit.GITHUB_GRAPHQL_URL)
        self.assertNotIn("mutation", post_calls[0][2].lower())

    def test_proposed_action_rules(self) -> None:
        base_repo = {
            "name": "sample",
            "html_url": "https://github.com/nadarallen/sample",
            "description": "Valid description",
            "fork": False,
            "archived": False,
            "topics": ["python"],
            "license": {"spdx_id": "MIT"},
            "pushed_at": "2026-12-01T00:00:00Z",
            "private": False,
        }

        self.assertEqual(
            repo_audit.propose_action(base_repo, pinned=True, now=FIXED_NOW),
            "keep",
        )
        self.assertEqual(
            repo_audit.propose_action(
                {**base_repo, "description": ""}, pinned=False, now=FIXED_NOW
            ),
            'describe: "..."',
        )
        self.assertEqual(
            repo_audit.propose_action(
                {**base_repo, "topics": []}, pinned=False, now=FIXED_NOW
            ),
            "add topics",
        )
        self.assertEqual(
            repo_audit.propose_action(
                {**base_repo, "license": None}, pinned=False, now=FIXED_NOW
            ),
            "add LICENSE (MIT?)",
        )
        self.assertEqual(
            repo_audit.propose_action(
                {**base_repo, "fork": True, "description": "", "license": None},
                pinned=True,
                now=FIXED_NOW,
            ),
            "unpin",
        )
        self.assertEqual(
            repo_audit.propose_action(
                {**base_repo, "fork": True, "description": "", "license": None},
                pinned=False,
                now=FIXED_NOW,
            ),
            "keep",
        )
        self.assertEqual(
            repo_audit.propose_action(
                {**base_repo, "description": None}, pinned=True, now=FIXED_NOW
            ),
            'unpin; describe: "..."',
        )
        self.assertEqual(
            repo_audit.propose_action(
                {
                    **base_repo,
                    "description": "",
                    "topics": [],
                    "license": None,
                    "pushed_at": "2024-06-01T00:00:00Z",
                },
                pinned=False,
                now=FIXED_NOW,
            ),
            "archive",
        )

    def test_without_token_marks_pinned_unknown_and_skips_graphql(self) -> None:
        repos, _ = repo_audit.load_fixture(FIXTURE_PATH)
        methods: list[str] = []

        def fake_urlopen(
            req: urllib.request.Request, timeout: int = 10
        ) -> _FakeResponse:
            methods.append(req.get_method())
            return _FakeResponse(repos)

        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "hygiene.md"
            env = {k: v for k, v in os.environ.items() if k != "GITHUB_TOKEN"}
            with (
                mock.patch.dict(os.environ, env, clear=True),
                mock.patch.object(
                    repo_audit.urllib.request, "urlopen", side_effect=fake_urlopen
                ),
            ):
                rc = repo_audit.main(["--output", str(out_path)])

            self.assertEqual(rc, 0)
            self.assertEqual(methods, ["GET"])
            content = out_path.read_text(encoding="utf-8")
            self.assertIn("| unknown |", content)

    def test_cli_offline_writes_report_and_never_prints_token(self) -> None:
        secret_token = "ghp_super_secret_token_12345"
        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "hygiene.md"
            stdout = io.StringIO()
            stderr = io.StringIO()
            with (
                mock.patch.dict(os.environ, {"GITHUB_TOKEN": secret_token}),
                redirect_stdout(stdout),
                redirect_stderr(stderr),
            ):
                rc = repo_audit.main(
                    ["--offline", str(FIXTURE_PATH), "--output", str(out_path)]
                )

            self.assertEqual(rc, 0)
            report = out_path.read_text(encoding="utf-8")
            self.assertNotIn(secret_token, stdout.getvalue())
            self.assertNotIn(secret_token, stderr.getvalue())
            self.assertNotIn(secret_token, report)

    def test_cli_error_exits_2_without_touching_output_or_printing_token(self) -> None:
        secret_token = "ghp_leaked_token_999"
        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "hygiene.md"
            out_path.write_text("existing report\n", encoding="utf-8")

            def failing_urlopen(
                req: urllib.request.Request, timeout: int = 10
            ) -> object:
                url = req.full_url
                raise urllib.error.HTTPError(
                    f"{url}?token={secret_token}",
                    401,
                    "Unauthorized",
                    Message(),
                    io.BytesIO(b""),
                )

            stdout = io.StringIO()
            stderr = io.StringIO()
            with (
                mock.patch.dict(os.environ, {"GITHUB_TOKEN": secret_token}),
                mock.patch.object(
                    repo_audit.urllib.request, "urlopen", side_effect=failing_urlopen
                ),
                redirect_stdout(stdout),
                redirect_stderr(stderr),
            ):
                rc = repo_audit.main(["--output", str(out_path)])

            self.assertEqual(rc, 2)
            self.assertEqual(out_path.read_text(encoding="utf-8"), "existing report\n")
            self.assertNotIn(secret_token, stdout.getvalue())
            self.assertNotIn(secret_token, stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
