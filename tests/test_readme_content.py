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


if __name__ == "__main__":
    unittest.main()
