import unittest

from scripts.update_readme import splice


class TestSplice(unittest.TestCase):
    def test_splice_replaces_only_between_markers(self) -> None:
        readme = (
            "# Header\n\n"
            "Intro paragraph.\n\n"
            "<!-- projects:start -->\n"
            "old table\n"
            "<!-- projects:end -->\n\n"
            "## Existing work\n"
            "- item\n"
        )
        result = splice(readme, "| A | B |\n|---|---|\n| x | y |")
        expected = (
            "# Header\n\n"
            "Intro paragraph.\n\n"
            "<!-- projects:start -->\n"
            "| A | B |\n|---|---|\n| x | y |\n"
            "<!-- projects:end -->\n\n"
            "## Existing work\n"
            "- item\n"
        )
        self.assertEqual(result, expected)

    def test_splice_idempotent(self) -> None:
        readme = (
            "# Title\n<!-- projects:start -->\nold\n<!-- projects:end -->\nFooter\n"
        )
        generated = "| Project |\n|---|\n| a |"
        first = splice(readme, generated)
        second = splice(first, generated)
        self.assertEqual(first, second)

    def test_splice_missing_marker_raises(self) -> None:
        with self.assertRaises(ValueError):
            splice("no markers here\n", "content")
        with self.assertRaises(ValueError):
            splice("<!-- projects:start -->\nmissing end\n", "content")
        with self.assertRaises(ValueError):
            splice("missing start\n<!-- projects:end -->\n", "content")

    def test_splice_duplicate_marker_raises(self) -> None:
        dup_start = (
            "<!-- projects:start -->\n<!-- projects:start -->\n<!-- projects:end -->\n"
        )
        with self.assertRaises(ValueError):
            splice(dup_start, "content")

        dup_end = (
            "<!-- projects:start -->\n<!-- projects:end -->\n<!-- projects:end -->\n"
        )
        with self.assertRaises(ValueError):
            splice(dup_end, "content")

    def test_splice_out_of_order_markers_raises(self) -> None:
        reversed_markers = "<!-- projects:end -->\n<!-- projects:start -->\n"
        with self.assertRaises(ValueError):
            splice(reversed_markers, "content")

    def test_splice_preserves_trailing_newline(self) -> None:
        readme = "Header\n<!-- projects:start -->\nold\n<!-- projects:end -->\n"
        result = splice(readme, "new")
        self.assertTrue(result.endswith("\n"))
        self.assertFalse(result.endswith("\n\n"))


if __name__ == "__main__":
    unittest.main()
