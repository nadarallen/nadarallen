"""Generate the projects section of the profile README from projects.json and GitHub data."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

VALID_SECTIONS = frozenset({"shipped", "building"})


@dataclass(frozen=True)
class ProjectConfig:
    """Validated project entry from projects.json."""

    repo: str
    pitch: str
    stack: str
    section: str
    demo: str | None = None


def _validate_demo(demo: object, repo: str) -> str | None:
    if demo is None:
        return None
    if isinstance(demo, str):
        parsed = urlparse(demo)
        if parsed.scheme == "https" and parsed.netloc:
            return demo
    raise ValueError(f"Project {repo!r} demo must be an https:// URL or null: {demo!r}")


def _parse_entry(raw: object, seen_repos: set[str]) -> ProjectConfig:
    if not isinstance(raw, dict):
        raise TypeError("Each project entry in config must be a JSON object")

    repo = raw.get("repo")
    if not isinstance(repo, str) or not repo.strip():
        raise ValueError("Project entry missing non-empty 'repo' string")
    if repo in seen_repos:
        raise ValueError(f"Duplicate repo in config: {repo!r}")
    seen_repos.add(repo)

    pitch = raw.get("pitch")
    if not isinstance(pitch, str) or not pitch.strip():
        raise ValueError(f"Project {repo!r} must have a non-empty 'pitch'")

    stack = raw.get("stack")
    if not isinstance(stack, str) or not stack.strip():
        raise ValueError(f"Project {repo!r} must have a non-empty 'stack'")

    section = raw.get("section")
    if not isinstance(section, str) or section not in VALID_SECTIONS:
        raise ValueError(
            f"Project {repo!r} has invalid section {section!r}; expected one of {sorted(VALID_SECTIONS)}"
        )

    demo = _validate_demo(raw.get("demo"), repo)
    return ProjectConfig(
        repo=repo, pitch=pitch, stack=stack, section=section, demo=demo
    )


def load_config(path: str | Path) -> list[ProjectConfig]:
    """Load and validate project entries from a JSON config file, preserving order."""
    raw_text = Path(path).read_text(encoding="utf-8")
    data = json.loads(raw_text)
    if not isinstance(data, list):
        raise TypeError("Config JSON root must be a list of project objects")

    seen_repos: set[str] = set()
    return [_parse_entry(item, seen_repos) for item in data]
