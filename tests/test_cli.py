import io
import json
import os
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stderr, redirect_stdout
from email.message import Message
from pathlib import Path
from typing import Self
from unittest import mock

from scripts import update_readme


class _FakeResponse:
    def __init__(self, payload: dict[str, object]) -> None:
        self._data = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._data

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *args: object) -> None:
        return None


def _http_error(url: str, code: int) -> urllib.error.HTTPError:
    return urllib.error.HTTPError(url, code, f"HTTP {code}", Message(), io.BytesIO(b""))


class TestCLI(unittest.TestCase):
    def _make_workspace(
        self,
        *,
        status_cell: str = "old status",
        with_config: bool = True,
    ) -> tuple[Path, Path, Path]:
        tmp_dir = Path(tempfile.mkdtemp())
        self.addCleanup(
            lambda: [p.unlink() for p in tmp_dir.iterdir()] and tmp_dir.rmdir()
        )

        config_path = tmp_dir / "projects.json"
        if with_config:
            config_path.write_text(
                json.dumps(
                    [
                        {
                            "repo": "hostpulse",
                            "pitch": "Host monitor",
                            "stack": "Go",
                            "section": "building",
                            "demo": None,
                        },
                        {
                            "repo": "websec-audit",
                            "pitch": "Auditor",
                            "stack": "Rust",
                            "section": "building",
                            "demo": None,
                        },
                        {
                            "repo": "Text_Distance_Rust",
                            "pitch": "Rust port; team project",
                            "stack": "Rust, Python",
                            "section": "shipped",
                            "demo": "https://text-distance-rust.vercel.app",
                        },
                    ]
                ),
                encoding="utf-8",
            )

        fixture_path = tmp_dir / "repos.json"
        fixture_path.write_text(
            json.dumps(
                {
                    "hostpulse": {
                        "repo": {
                            "name": "hostpulse",
                            "html_url": "https://github.com/nadarallen/hostpulse",
                            "topics": [],
                        },
                        "release": {
                            "tag_name": "v0.1.0",
                            "html_url": "https://github.com/nadarallen/hostpulse/releases/tag/v0.1.0",
                            "draft": False,
                            "prerelease": False,
                        },
                    },
                    "websec-audit": {
                        "repo": {
                            "name": "websec-audit",
                            "html_url": "https://github.com/nadarallen/websec-audit",
                            "topics": ["status-in-progress"],
                        },
                        "release": None,
                    },
                }
            ),
            encoding="utf-8",
        )

        readme_path = tmp_dir / "README.md"
        readme_path.write_text(
            "# Profile\n\n"
            "<!-- projects:start -->\n"
            f"| [hostpulse](https://github.com/nadarallen/hostpulse) | Host monitor | Go | {status_cell} |\n"
            "<!-- projects:end -->\n",
            encoding="utf-8",
        )
        return config_path, fixture_path, readme_path

    def test_cli_offline_writes_expected_readme(self) -> None:
        config_path, fixture_path, readme_path = self._make_workspace()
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
        self.assertEqual(rc, 0)
        text = readme_path.read_text(encoding="utf-8")
        self.assertLess(text.index("### Shipped"), text.index("### Building now"))
        self.assertIn(
            "| [Text_Distance_Rust](https://github.com/nadarallen/Text_Distance_Rust) "
            "| Rust port; team project ([Demo](https://text-distance-rust.vercel.app)) "
            "| Rust, Python |",
            text,
        )
        self.assertIn(
            "[released v0.1.0](https://github.com/nadarallen/hostpulse/releases/tag/v0.1.0)",
            text,
        )
        self.assertIn(
            "| [websec-audit](https://github.com/nadarallen/websec-audit) | Auditor | Rust | in progress |",
            text,
        )
        self.assertTrue(text.endswith("\n"))
        self.assertFalse(text.endswith("\n\n"))

    def test_cli_check_mode_exit_codes(self) -> None:
        config_path, fixture_path, readme_path = self._make_workspace()
        before = readme_path.read_text(encoding="utf-8")

        rc_changed = update_readme.main(
            [
                "--offline",
                str(fixture_path),
                "--readme",
                str(readme_path),
                "--config",
                str(config_path),
                "--check",
            ]
        )
        self.assertEqual(rc_changed, 1)
        self.assertEqual(readme_path.read_text(encoding="utf-8"), before)

        rc_write = update_readme.main(
            [
                "--offline",
                str(fixture_path),
                "--readme",
                str(readme_path),
                "--config",
                str(config_path),
            ]
        )
        self.assertEqual(rc_write, 0)

        rc_unchanged = update_readme.main(
            [
                "--offline",
                str(fixture_path),
                "--readme",
                str(readme_path),
                "--config",
                str(config_path),
                "--check",
            ]
        )
        self.assertEqual(rc_unchanged, 0)

    def test_cli_api_error_leaves_readme_untouched(self) -> None:
        config_path, _, readme_path = self._make_workspace()
        original = readme_path.read_text(encoding="utf-8")

        with mock.patch(
            "scripts.update_readme.urllib.request.urlopen",
            side_effect=urllib.error.URLError("network down"),
        ):
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                rc = update_readme.main(
                    ["--readme", str(readme_path), "--config", str(config_path)]
                )

        self.assertEqual(rc, 2)
        self.assertEqual(readme_path.read_text(encoding="utf-8"), original)

    def test_cli_release_404_means_no_release(self) -> None:
        config_path, _, readme_path = self._make_workspace()

        def fake_urlopen(
            req: urllib.request.Request, timeout: int = 10
        ) -> _FakeResponse:
            self.assertEqual(timeout, 10)
            self.assertEqual(req.get_header("X-github-api-version"), "2022-11-28")
            url = req.full_url
            if url.endswith("/releases/latest"):
                raise _http_error(url, 404)
            if url.endswith("/repos/nadarallen/hostpulse"):
                return _FakeResponse(
                    {
                        "name": "hostpulse",
                        "html_url": "https://github.com/nadarallen/hostpulse",
                        "topics": [],
                    }
                )
            if url.endswith("/repos/nadarallen/websec-audit"):
                return _FakeResponse(
                    {
                        "name": "websec-audit",
                        "html_url": "https://github.com/nadarallen/websec-audit",
                        "topics": ["status-in-progress"],
                    }
                )
            raise AssertionError(f"Unexpected URL {url}")

        with (
            mock.patch.dict(os.environ, {}, clear=False),
            mock.patch(
                "scripts.update_readme.urllib.request.urlopen", side_effect=fake_urlopen
            ),
        ):
            os.environ.pop("GITHUB_TOKEN", None)
            rc = update_readme.main(
                ["--readme", str(readme_path), "--config", str(config_path)]
            )

        self.assertEqual(rc, 0)
        text = readme_path.read_text(encoding="utf-8")
        self.assertIn(
            "| [Text_Distance_Rust](https://github.com/nadarallen/Text_Distance_Rust) "
            "| Rust port; team project ([Demo](https://text-distance-rust.vercel.app)) "
            "| Rust, Python |",
            text,
        )
        self.assertIn(
            "| [hostpulse](https://github.com/nadarallen/hostpulse) | Host monitor | Go | planning |",
            text,
        )
        self.assertIn(
            "| [websec-audit](https://github.com/nadarallen/websec-audit) | Auditor | Rust | in progress |",
            text,
        )

    def test_cli_never_logs_token(self) -> None:
        config_path, _, readme_path = self._make_workspace()
        secret_token = "ghp_super_secret_test_token_12345"

        def failing_urlopen(
            req: urllib.request.Request, timeout: int = 10
        ) -> _FakeResponse:
            self.assertEqual(req.get_header("Authorization"), f"Bearer {secret_token}")
            raise RuntimeError(f"boom with token {secret_token}")

        stdout = io.StringIO()
        stderr = io.StringIO()
        with (
            mock.patch.dict(os.environ, {"GITHUB_TOKEN": secret_token}),
            mock.patch(
                "scripts.update_readme.urllib.request.urlopen",
                side_effect=failing_urlopen,
            ),
            redirect_stdout(stdout),
            redirect_stderr(stderr),
        ):
            rc = update_readme.main(
                ["--readme", str(readme_path), "--config", str(config_path)]
            )

        self.assertEqual(rc, 2)
        self.assertNotIn(secret_token, stdout.getvalue())
        self.assertNotIn(secret_token, stderr.getvalue())

    def test_cli_retries_5xx_twice(self) -> None:
        config_path, _, readme_path = self._make_workspace()
        calls = {"count": 0}

        def flaky_urlopen(
            req: urllib.request.Request, timeout: int = 10
        ) -> _FakeResponse:
            calls["count"] += 1
            if calls["count"] <= 2:
                raise _http_error(req.full_url, 502)
            if req.full_url.endswith("/releases/latest"):
                raise _http_error(req.full_url, 404)
            return _FakeResponse(
                {
                    "name": req.full_url.rsplit("/", 1)[-1],
                    "html_url": f"https://github.com/nadarallen/{req.full_url.rsplit('/', 1)[-1]}",
                    "topics": [],
                }
            )

        with (
            mock.patch("scripts.update_readme.time.sleep"),
            mock.patch(
                "scripts.update_readme.urllib.request.urlopen",
                side_effect=flaky_urlopen,
            ),
        ):
            rc = update_readme.main(
                ["--readme", str(readme_path), "--config", str(config_path)]
            )

        self.assertEqual(rc, 0)
        self.assertGreaterEqual(calls["count"], 3)

    def test_cli_write_failure_leaves_readme_untouched(self) -> None:
        config_path, fixture_path, readme_path = self._make_workspace()
        original_bytes = readme_path.read_bytes()
        before_files = sorted(p.name for p in readme_path.parent.iterdir())
        real_named_temp = tempfile.NamedTemporaryFile

        def failing_named_temp(*args: object, **kwargs: object) -> object:
            tmp = real_named_temp(*args, **kwargs)
            real_write = tmp.write

            def partial_write(data: str) -> int:
                real_write(data[:5])
                raise OSError("disk full")

            tmp.write = partial_write  # type: ignore[method-assign]
            return tmp

        stderr = io.StringIO()
        with (
            mock.patch(
                "scripts.update_readme.tempfile.NamedTemporaryFile",
                side_effect=failing_named_temp,
            ),
            redirect_stderr(stderr),
        ):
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
        self.assertEqual(readme_path.read_bytes(), original_bytes)
        self.assertEqual(
            sorted(p.name for p in readme_path.parent.iterdir()), before_files
        )

    def test_committed_readme_matches_offline_fixture(self) -> None:
        repo_root = Path(__file__).resolve().parent.parent
        rc = update_readme.main(
            [
                "--offline",
                str(repo_root / "tests" / "fixtures" / "repos.json"),
                "--check",
                "--readme",
                str(repo_root / "README.md"),
                "--config",
                str(repo_root / "projects.json"),
            ]
        )
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
