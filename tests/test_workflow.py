import re
import unittest
from pathlib import Path

WORKFLOW_PATH = Path(".github/workflows/update-readme.yml")
USES_RE = re.compile(r"^\s*(?:-\s+)?uses:\s*['\"]?([^'\"\s#]+)['\"]?")
SHA_PIN_RE = re.compile(r"^[^@]+@[0-9a-f]{40}$")


def _parse_top_level_permissions(text: str) -> dict[str, str]:
    """Extract key: value pairs under the top-level permissions block."""
    perms: dict[str, str] = {}
    in_perms = False
    for line in text.splitlines():
        stripped = line.split("#", 1)[0].rstrip()
        if not stripped:
            continue
        if not line[0].isspace():
            if in_perms:
                break
            if stripped == "permissions:":
                in_perms = True
                continue
            if stripped.startswith("permissions:"):
                raise AssertionError(
                    f"Expected block mapping for permissions, got: {stripped!r}"
                )
        elif in_perms:
            key, sep, value = stripped.strip().partition(":")
            if not sep:
                raise AssertionError(f"Unexpected permissions line: {stripped!r}")
            perms[key.strip()] = value.strip()
    return perms


class TestWorkflow(unittest.TestCase):
    def test_workflow_actions_pinned_to_sha(self) -> None:
        text = WORKFLOW_PATH.read_text(encoding="utf-8")
        uses_refs = [
            match.group(1)
            for line in text.splitlines()
            if (match := USES_RE.match(line)) is not None
        ]
        self.assertGreater(len(uses_refs), 0)
        for ref in uses_refs:
            self.assertRegex(ref, SHA_PIN_RE)

    def test_workflow_permissions_minimal(self) -> None:
        text = WORKFLOW_PATH.read_text(encoding="utf-8")
        self.assertNotIn("write-all", text)
        self.assertNotIn("read-all", text)
        self.assertEqual(
            len(re.findall(r"^\s*permissions:", text, re.MULTILINE)),
            1,
        )
        self.assertEqual(_parse_top_level_permissions(text), {"contents": "write"})


if __name__ == "__main__":
    unittest.main()
