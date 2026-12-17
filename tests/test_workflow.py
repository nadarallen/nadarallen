import re
import unittest
from pathlib import Path

WORKFLOWS_DIR = Path(__file__).resolve().parents[1] / ".github" / "workflows"
USES_RE = re.compile(r"^\s*(?:-\s+)?uses:\s*['\"]?([^'\"\s#]+)['\"]?")
SHA_PIN_RE = re.compile(r"^[^@]+@[0-9a-f]{40}$")


def _workflow_files() -> list[Path]:
    files = sorted(
        p
        for p in WORKFLOWS_DIR.iterdir()
        if p.is_file() and p.suffix in {".yml", ".yaml"}
    )
    if not files:
        raise AssertionError(f"No workflow files found in {WORKFLOWS_DIR}")
    return files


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
        for workflow_path in _workflow_files():
            with self.subTest(workflow=workflow_path.name):
                text = workflow_path.read_text(encoding="utf-8")
                uses_refs = [
                    match.group(1)
                    for line in text.splitlines()
                    if (match := USES_RE.match(line)) is not None
                ]
                self.assertGreater(len(uses_refs), 0)
                for ref in uses_refs:
                    self.assertRegex(ref, SHA_PIN_RE)

    def test_workflow_permissions_minimal(self) -> None:
        for workflow_path in _workflow_files():
            with self.subTest(workflow=workflow_path.name):
                text = workflow_path.read_text(encoding="utf-8")
                self.assertNotIn("write-all", text)
                self.assertNotIn("read-all", text)
                self.assertEqual(
                    len(re.findall(r"^\s*permissions:", text, re.MULTILINE)),
                    1,
                )
                perms = _parse_top_level_permissions(text)
                self.assertEqual(list(perms.keys()), ["contents"])
                self.assertIn(perms["contents"], {"read", "write"})

    def test_ci_permissions_read_only(self) -> None:
        text = (WORKFLOWS_DIR / "ci.yml").read_text(encoding="utf-8")
        self.assertEqual(_parse_top_level_permissions(text), {"contents": "read"})
        self.assertNotIn("secrets.", text)
        self.assertNotIn("pull_request_target", text)

    def test_ci_has_timeout_and_concurrency(self) -> None:
        text = (WORKFLOWS_DIR / "ci.yml").read_text(encoding="utf-8")
        self.assertRegex(text, r"(?m)^\s+timeout-minutes:\s*5$")
        self.assertRegex(text, r"(?m)^concurrency:\s*$")
        self.assertRegex(text, r"(?m)^\s+group:.*\$\{\{\s*github\.ref\s*\}\}")
        self.assertRegex(text, r"(?m)^\s+cancel-in-progress:\s*true$")


if __name__ == "__main__":
    unittest.main()
