import json
import tempfile
import unittest
from pathlib import Path

from scripts.update_readme import ProjectConfig, load_config


class TestConfig(unittest.TestCase):
    def _write_config(self, entries: object) -> Path:
        with tempfile.NamedTemporaryFile(
            "w", suffix=".json", delete=False, encoding="utf-8"
        ) as tmp:
            path = Path(tmp.name)
            self.addCleanup(lambda: path.unlink(missing_ok=True))
            json.dump(entries, tmp)
        return path

    def test_load_config_preserves_order(self) -> None:
        path = self._write_config(
            [
                {
                    "repo": "alpha",
                    "pitch": "First project",
                    "stack": "Go",
                    "section": "building",
                    "demo": None,
                },
                {
                    "repo": "beta",
                    "pitch": "Second project",
                    "stack": "Rust",
                    "section": "shipped",
                    "demo": "https://example.com",
                },
            ]
        )
        configs = load_config(path)
        self.assertEqual(
            configs,
            [
                ProjectConfig(
                    repo="alpha",
                    pitch="First project",
                    stack="Go",
                    section="building",
                    demo=None,
                ),
                ProjectConfig(
                    repo="beta",
                    pitch="Second project",
                    stack="Rust",
                    section="shipped",
                    demo="https://example.com",
                ),
            ],
        )

    def test_load_config_rejects_duplicate_repo(self) -> None:
        path = self._write_config(
            [
                {
                    "repo": "dup",
                    "pitch": "One",
                    "stack": "Go",
                    "section": "building",
                    "demo": None,
                },
                {
                    "repo": "dup",
                    "pitch": "Two",
                    "stack": "Rust",
                    "section": "shipped",
                    "demo": None,
                },
            ]
        )
        with self.assertRaises(ValueError):
            load_config(path)

    def test_load_config_rejects_empty_pitch(self) -> None:
        for bad_pitch in ("", "   ", None):
            path = self._write_config(
                [
                    {
                        "repo": "hostpulse",
                        "pitch": bad_pitch,
                        "stack": "Go",
                        "section": "building",
                        "demo": None,
                    }
                ]
            )
            with self.assertRaises(ValueError):
                load_config(path)

    def test_load_config_rejects_non_https_demo(self) -> None:
        for bad_demo in (
            "http://example.com",
            "ftp://example.com",
            "example.com",
            "https://",
            123,
        ):
            path = self._write_config(
                [
                    {
                        "repo": "hostpulse",
                        "pitch": "Monitor",
                        "stack": "Go",
                        "section": "building",
                        "demo": bad_demo,
                    }
                ]
            )
            with self.assertRaises(ValueError):
                load_config(path)

    def test_load_config_rejects_unknown_section(self) -> None:
        path = self._write_config(
            [
                {
                    "repo": "hostpulse",
                    "pitch": "Monitor",
                    "stack": "Go",
                    "section": "archived",
                    "demo": None,
                }
            ]
        )
        with self.assertRaises(ValueError):
            load_config(path)

    def test_load_config_rejects_invalid_repo_name(self) -> None:
        for bad_repo in (
            ".",
            "..",
            "../other",
            "../../users/x",
            "owner/repo",
            "bad repo",
            "repo?x=1",
            "repo\n",
        ):
            path = self._write_config(
                [
                    {
                        "repo": bad_repo,
                        "pitch": "Monitor",
                        "stack": "Go",
                        "section": "building",
                        "demo": None,
                    }
                ]
            )
            with self.subTest(repo=bad_repo), self.assertRaises(ValueError):
                load_config(path)

    def test_load_config_rejects_unsafe_demo_url(self) -> None:
        for bad_demo in (
            "https://example.com/a|b",
            "https://example.com/a)b",
            "https://example.com/a(b",
            "https://example.com/a b",
            "https://example.com/a\tb",
            "https://example.com/a\nb",
            "https://example.com/a<b",
            "https://example.com/a>b",
        ):
            path = self._write_config(
                [
                    {
                        "repo": "hostpulse",
                        "pitch": "Monitor",
                        "stack": "Go",
                        "section": "building",
                        "demo": bad_demo,
                    }
                ]
            )
            with self.subTest(demo=bad_demo), self.assertRaises(ValueError):
                load_config(path)

    def test_real_projects_json_is_valid(self) -> None:
        configs = load_config(Path("projects.json"))
        self.assertEqual(configs[0].repo, "Text_Distance_Rust")
        self.assertEqual(len(configs), 10)

    def test_major_entry_requires_role(self) -> None:
        path = self._write_config(
            [{"repo": "fork", "pitch": "P", "stack": "Py", "section": "major"}]
        )
        with self.assertRaises(ValueError):
            load_config(path)

    def test_role_is_loaded(self) -> None:
        path = self._write_config(
            [
                {
                    "repo": "fork",
                    "pitch": "P",
                    "stack": "Py",
                    "section": "major",
                    "role": "Built auth",
                }
            ]
        )
        self.assertEqual(load_config(path)[0].role, "Built auth")

    def test_blank_role_rejected(self) -> None:
        path = self._write_config(
            [
                {
                    "repo": "x",
                    "pitch": "P",
                    "stack": "Py",
                    "section": "shipped",
                    "role": " ",
                }
            ]
        )
        with self.assertRaises(ValueError):
            load_config(path)


if __name__ == "__main__":
    unittest.main()
