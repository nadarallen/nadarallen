import unittest

from scripts.update_readme import (
    ProjectConfig,
    derive_status,
    render_projects,
    render_section,
)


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

    def test_render_two_sections_order(self) -> None:
        shipped = ProjectConfig(
            repo="alpha", pitch="Shipped tool", stack="Rust", section="shipped"
        )
        building = ProjectConfig(
            repo="beta", pitch="Building tool", stack="Go", section="building"
        )

        both = render_projects([building, shipped], {})
        self.assertIn("### Shipped", both)
        self.assertIn("### Building now", both)
        self.assertLess(both.index("### Shipped"), both.index("### Building now"))

        only_building = render_projects([building], {})
        self.assertNotIn("### Shipped", only_building)
        self.assertIn("### Building now", only_building)

        only_shipped = render_projects([shipped], {})
        self.assertIn("### Shipped", only_shipped)
        self.assertNotIn("### Building now", only_shipped)

        self.assertEqual(render_projects([], {}), "")

    def test_shipped_section_omits_status_column(self) -> None:
        configs = [
            ProjectConfig(
                repo="Text_Distance_Rust",
                pitch="Rust port; team project",
                stack="Rust, Python",
                section="shipped",
                demo="https://text-distance-rust.vercel.app",
            ),
            ProjectConfig(
                repo="My-Blog",
                pitch="Flask blog",
                stack="Python, Flask",
                section="shipped",
                demo=None,
            ),
        ]
        # Even if repo_data contains release info, shipped rows ignore status.
        repo_data = {
            "Text_Distance_Rust": {
                "repo": {"topics": ["status-planning"]},
                "release": {"tag_name": "v1.0.0", "draft": False, "prerelease": False},
            }
        }
        rendered = render_section("shipped", configs, repo_data)
        lines = rendered.splitlines()
        self.assertEqual(lines[0], "| Project | What it does | Stack |")
        self.assertEqual(lines[1], "|---|---|---|")
        self.assertNotIn("Status", rendered)
        self.assertNotIn("released", rendered)
        self.assertNotIn("planning", rendered)
        self.assertEqual(lines[2].count("|"), 4)
        self.assertIn(
            "Rust port; team project ([Demo](https://text-distance-rust.vercel.app))",
            lines[2],
        )
        self.assertEqual(lines[3].count("|"), 4)
        self.assertNotIn("Demo", lines[3])

    def test_major_section_has_role_column(self) -> None:
        cfg = ProjectConfig(
            repo="fork",
            pitch="Team project",
            stack="Python",
            section="major",
            role="Trained the model",
        )
        rendered = render_section("major", [cfg], {})
        self.assertIn("| Project | What it is | My role | Stack |", rendered)
        self.assertIn("| Team project | Trained the model | Python |", rendered)

    def test_section_order_shipped_major_early(self) -> None:
        configs = [
            ProjectConfig(repo="e", pitch="Early", stack="Py", section="early"),
            ProjectConfig(
                repo="m", pitch="Major", stack="Py", section="major", role="Role"
            ),
            ProjectConfig(repo="s", pitch="Shipped", stack="Go", section="shipped"),
        ]
        out = render_projects(configs, {})
        self.assertLess(out.index("### Shipped"), out.index("### Major projects"))
        self.assertLess(
            out.index("### Major projects"), out.index("### Early ML projects")
        )


if __name__ == "__main__":
    unittest.main()
