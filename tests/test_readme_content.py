import re
import unittest
from pathlib import Path

README_PATH = Path(__file__).resolve().parent.parent / "README.md"


class TestReadmeContent(unittest.TestCase):
    def test_coffee_link_is_https_and_single(self) -> None:
        text = README_PATH.read_text(encoding="utf-8")
        all_mentions = re.findall(r"buymeacoffee\.com", text, flags=re.IGNORECASE)
        https_links = re.findall(
            r"https://[^\s)\]>]*buymeacoffee\.com[^\s)\]>]*",
            text,
            flags=re.IGNORECASE,
        )
        self.assertEqual(len(all_mentions), 1)
        self.assertEqual(len(https_links), 1)

    def test_header_uses_display_name(self) -> None:
        lines = README_PATH.read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines[0], "# Hi, I'm Allen Salmo")

    def test_only_allowed_email_present(self) -> None:
        text = README_PATH.read_text(encoding="utf-8")
        emails = re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
        self.assertTrue(emails)
        self.assertEqual(set(emails), {"allensalmo@outlook.com"})

    def test_readme_has_no_phone_or_local_paths(self) -> None:
        text = README_PATH.read_text(encoding="utf-8")
        self.assertIsNone(
            re.search(r"(/home/|/Users/|file://|\b[A-Za-z]:\\)", text),
            "README must not contain local filesystem paths",
        )
        self.assertIsNone(
            re.search(r"(\+91|\+\d[\d\s()-]{6,}\d|(?<!\d)\d{10}(?!\d))", text),
            "README must not contain phone numbers",
        )

    def test_all_images_have_alt_text(self) -> None:
        text = README_PATH.read_text(encoding="utf-8")
        images = re.findall(r"!\[([^\]]*)\]", text)
        self.assertGreater(len(images), 0)
        for alt in images:
            self.assertTrue(
                alt.strip(), "Every Markdown image must have non-empty alt text"
            )

    def test_readme_line_budget(self) -> None:
        lines = README_PATH.read_text(encoding="utf-8").splitlines()
        self.assertLessEqual(len(lines), 120)

    def test_markers_present_once(self) -> None:
        text = README_PATH.read_text(encoding="utf-8")
        start_marker = "<!-- projects:start -->"
        end_marker = "<!-- projects:end -->"
        self.assertEqual(text.count(start_marker), 1)
        self.assertEqual(text.count(end_marker), 1)
        self.assertLess(text.index(start_marker), text.index(end_marker))


if __name__ == "__main__":
    unittest.main()
