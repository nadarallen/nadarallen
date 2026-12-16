"""Generate the projects section of the profile README from projects.json and GitHub data."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

GITHUB_OWNER = "nadarallen"
VALID_SECTIONS = frozenset({"shipped", "building"})
START_MARKER = "<!-- projects:start -->"
END_MARKER = "<!-- projects:end -->"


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


def _escape_cell(text: str) -> str:
    return " ".join(text.splitlines()).replace("|", "\\|")


def _valid_release(release_json: Mapping[str, Any] | None) -> Mapping[str, Any] | None:
    if not isinstance(release_json, Mapping):
        return None
    if release_json.get("draft") or release_json.get("prerelease"):
        return None
    tag = release_json.get("tag_name")
    if not isinstance(tag, str) or not tag.strip():
        return None
    return release_json


def derive_status(
    repo_json: Mapping[str, Any] | None,
    latest_release_json: Mapping[str, Any] | None,
) -> str:
    """Derive honest project status from latest release or repo topics."""
    release = _valid_release(latest_release_json)
    if release is not None:
        tag = str(release["tag_name"]).strip()
        version = tag if tag.startswith("v") else f"v{tag}"
        return f"released {version}"

    topics_raw = repo_json.get("topics") if isinstance(repo_json, Mapping) else None
    topics = {str(t) for t in topics_raw} if isinstance(topics_raw, list) else set()
    if "status-in-progress" in topics:
        return "in progress"
    if "status-planning" in topics:
        return "planning"
    return "planning"


def _format_status_cell(
    repo_json: Mapping[str, Any] | None,
    latest_release_json: Mapping[str, Any] | None,
) -> str:
    status = derive_status(repo_json, latest_release_json)
    release = _valid_release(latest_release_json)
    if release is not None and status.startswith("released "):
        html_url = release.get("html_url")
        if isinstance(html_url, str) and html_url.startswith("https://"):
            return f"[{_escape_cell(status)}]({html_url})"
    return _escape_cell(status)


def render_section(
    section: str,
    configs: Sequence[ProjectConfig],
    repo_data: Mapping[str, Mapping[str, Any]],
) -> str:
    """Render a Markdown table for projects belonging to the given section."""
    if section not in VALID_SECTIONS:
        raise ValueError(f"Unknown section {section!r}")

    rows = [cfg for cfg in configs if cfg.section == section]
    if not rows:
        return ""

    lines = [
        "| Project | What it will be | Stack | Status |",
        "|---|---|---|---|",
    ]
    for cfg in rows:
        entry = repo_data.get(cfg.repo, {})
        repo_json = entry.get("repo") if isinstance(entry, Mapping) else None
        release_json = entry.get("release") if isinstance(entry, Mapping) else None

        repo_url = (
            repo_json.get("html_url")
            if isinstance(repo_json, Mapping)
            and isinstance(repo_json.get("html_url"), str)
            and str(repo_json.get("html_url")).startswith("https://")
            else f"https://github.com/{GITHUB_OWNER}/{cfg.repo}"
        )
        project_cell = f"[{_escape_cell(cfg.repo)}]({repo_url})"

        gh_desc = (
            str(repo_json.get("description") or "")
            if isinstance(repo_json, Mapping)
            else ""
        )
        pitch = cfg.pitch or gh_desc
        pitch_cell = _escape_cell(pitch)
        if cfg.demo is not None:
            pitch_cell = f"{pitch_cell} ([Demo]({cfg.demo}))"

        stack_cell = _escape_cell(cfg.stack)
        status_cell = _format_status_cell(repo_json, release_json)
        lines.append(
            f"| {project_cell} | {pitch_cell} | {stack_cell} | {status_cell} |"
        )

    return "\n".join(lines)


def splice(readme_text: str, generated: str) -> str:
    """Replace only the content between the projects markers in readme_text."""
    start_count = readme_text.count(START_MARKER)
    end_count = readme_text.count(END_MARKER)
    if start_count == 0 or end_count == 0:
        raise ValueError("Missing projects start or end marker")
    if start_count > 1 or end_count > 1:
        raise ValueError("Duplicate projects start or end marker")

    start_idx = readme_text.index(START_MARKER)
    end_idx = readme_text.index(END_MARKER)
    if start_idx >= end_idx:
        raise ValueError("Projects markers are out of order")

    prefix = readme_text[: start_idx + len(START_MARKER)]
    suffix = readme_text[end_idx:]
    body = generated.strip("\n")
    middle = f"\n{body}\n" if body else "\n"
    result = f"{prefix}{middle}{suffix}"
    return result.rstrip("\n") + "\n"
