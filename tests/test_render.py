import unittest

from scripts.update_readme import ProjectConfig, derive_status, render_section


class TestRender(unittest.TestCase):
    def test_status_release_wins_over_topic(self) -> None:
        repo_json = {"topics": ["status-in-progress", "status-planning"]}
        release_json = {
            "tag_name": "v0.1.0",
            "html_url": "https://github.com/nadarallen/hostpulse/releases/tag/v0.1.0",
            "draft": False,
            "prerelease": False,
        }
        self.assertEqual(derive_status(repo_json, release_json), "released v0.1.0")

    def test_status_ignores_draft_and_prerelease(self) -> None:
        repo_json = {"topics": ["status-in-progress"]}
        draft_release = {
            "tag_name": "v0.2.0",
            "html_url": "https://github.com/nadarallen/hostpulse/releases/tag/v0.2.0",
            "draft": True,
            "prerelease": False,
        }
        pre_release = {
            "tag_name": "v0.2.0-rc1",
            "html_url": "https://github.com/nadarallen/hostpulse/releases/tag/v0.2.0-rc1",
            "draft": False,
            "prerelease": True,
        }
        self.assertEqual(derive_status(repo_json, draft_release), "in progress")
        self.assertEqual(derive_status({"topics": []}, pre_release), "planning")

    def test_status_from_topic_in_progress(self) -> None:
        repo_json = {"topics": ["rust", "status-in-progress"]}
        self.assertEqual(derive_status(repo_json, None), "in progress")

    def test_status_default_planning(self) -> None:
        self.assertEqual(derive_status({"topics": []}, None), "planning")
        self.assertEqual(
            derive_status({"topics": ["status-planning"]}, None), "planning"
        )
        self.assertEqual(derive_status(None, None), "planning")

    def test_status_from_language_in_progress(self) -> None:
        self.assertEqual(
            derive_status({"topics": [], "language": "Rust"}, None),
            "in progress",
        )

    def test_status_topic_planning_overrides_language(self) -> None:
        self.assertEqual(
            derive_status({"topics": ["status-planning"], "language": "Rust"}, None),
            "planning",
        )

    def test_status_null_or_empty_language_is_planning(self) -> None:
        self.assertEqual(
            derive_status({"topics": [], "language": None}, None), "planning"
        )
        self.assertEqual(
            derive_status({"topics": [], "language": ""}, None), "planning"
        )
        self.assertEqual(
            derive_status({"topics": [], "language": "   "}, None), "planning"
        )

    def test_render_links_and_escapes_pipes(self) -> None:
        configs = [
            ProjectConfig(
                repo="hostpulse",
                pitch="Monitor A | B",
                stack="Go | Docker",
                section="building",
                demo=None,
            )
        ]
        repo_data = {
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
            }
        }
        rendered = render_section("building", configs, repo_data)
        self.assertIn("[hostpulse](https://github.com/nadarallen/hostpulse)", rendered)
        self.assertIn("Monitor A \\| B", rendered)
        self.assertIn("Go \\| Docker", rendered)
        self.assertIn(
            "[released v0.1.0](https://github.com/nadarallen/hostpulse/releases/tag/v0.1.0)",
            rendered,
        )

    def test_render_includes_demo_only_when_set(self) -> None:
        configs = [
            ProjectConfig(
                repo="alpha",
                pitch="With demo",
                stack="Go",
                section="building",
                demo="https://demo.example.com",
            ),
            ProjectConfig(
                repo="beta",
                pitch="Second project",
                stack="Rust",
                section="building",
                demo=None,
            ),
        ]
        rendered = render_section("building", configs, {})
        lines = rendered.splitlines()
        self.assertEqual(len(lines), 4)
        self.assertIn("[Demo](https://demo.example.com)", lines[2])
        self.assertNotIn("Demo", lines[3])
        self.assertNotIn("demo", lines[3])

    def test_render_is_deterministic(self) -> None:
        configs = [
            ProjectConfig(repo="b", pitch="Second", stack="Rust", section="building"),
            ProjectConfig(repo="a", pitch="First", stack="Go", section="building"),
        ]
        repo_data = {
            "a": {"repo": {"topics": ["status-in-progress"]}, "release": None},
            "b": {"repo": {"topics": []}, "release": None},
        }
        first = render_section("building", configs, repo_data)
        second = render_section("building", configs, repo_data)
        self.assertEqual(first, second)
        # Config order preserved: b appears before a
        self.assertLess(first.index("[b]"), first.index("[a]"))


if __name__ == "__main__":
    unittest.main()
