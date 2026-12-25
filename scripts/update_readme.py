"""Generate the projects section of the profile README from projects.json and GitHub data.

Offline fixture format (JSON object keyed by repository name):
{
  "<repo>": {
    "repo": {
      "name": "<repo>",
      "html_url": "https://github.com/nadarallen/<repo>",
      "description": "...",
      "topics": ["..."]
    },
    "release": {
      "tag_name": "vX.Y.Z",
      "html_url": "https://github.com/nadarallen/<repo>/releases/tag/vX.Y.Z",
      "draft": false,
      "prerelease": false
    } | null
  }
}
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.request
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

GITHUB_OWNER = "nadarallen"
GITHUB_API_BASE = "https://api.github.com"
GITHUB_API_VERSION = "2022-11-28"
REQUEST_TIMEOUT_SECONDS = 10
MAX_5XX_RETRIES = 2
RETRY_BACKOFF_SECONDS = 0.25
VALID_SECTIONS = frozenset({"shipped", "major", "early", "building"})
START_MARKER = "<!-- projects:start -->"
END_MARKER = "<!-- projects:end -->"
_REPO_NAME_RE = re.compile(r"[A-Za-z0-9._-]+")
_UNSAFE_DEMO_CHARS_RE = re.compile(r"[|()<>\s]")


@dataclass(frozen=True)
class ProjectConfig:
    """Validated project entry from projects.json."""

    repo: str
    pitch: str
    stack: str
    section: str
    demo: str | None = None
    role: str | None = None


def _validate_demo(demo: object, repo: str) -> str | None:
    if demo is None:
        return None
    if isinstance(demo, str) and not _UNSAFE_DEMO_CHARS_RE.search(demo):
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
    if repo in {".", ".."} or not _REPO_NAME_RE.fullmatch(repo):
        raise ValueError(
            f"Project 'repo' must match ^[A-Za-z0-9._-]+$ and not be '.' or '..': {repo!r}"
        )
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

    role = raw.get("role")
    if role is not None and (not isinstance(role, str) or not role.strip()):
        raise ValueError(f"Project {repo!r} 'role' must be a non-empty string or null")
    if section == "major" and role is None:
        raise ValueError(f"Project {repo!r} in section 'major' needs a 'role'")

    return ProjectConfig(
        repo=repo, pitch=pitch, stack=stack, section=section, demo=demo, role=role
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
    """Derive honest project status from release, repo topics, or language."""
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

    language = repo_json.get("language") if isinstance(repo_json, Mapping) else None
    if isinstance(language, str) and language.strip():
        return "in progress"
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


_SECTION_HEADINGS = (
    ("shipped", "### Shipped"),
    ("major", "### Major projects"),
    ("early", "### Early ML projects"),
    ("building", "### Building now"),
)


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

    include_status = section == "building"
    include_role = section == "major"
    if include_status:
        lines = [
            "| Project | What it will be | Stack | Status |",
            "|---|---|---|---|",
        ]
    elif include_role:
        lines = [
            "| Project | What it is | My role | Stack |",
            "|---|---|---|---|",
        ]
    else:
        lines = [
            "| Project | What it does | Stack |",
            "|---|---|---|",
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
        if include_role:
            cells = [project_cell, pitch_cell, _escape_cell(cfg.role or ""), stack_cell]
        else:
            cells = [project_cell, pitch_cell, stack_cell]
        if include_status:
            cells.append(_format_status_cell(repo_json, release_json))
        lines.append(f"| {' | '.join(cells)} |")

    return "\n".join(lines)


def render_projects(
    configs: Sequence[ProjectConfig],
    repo_data: Mapping[str, Mapping[str, Any]],
) -> str:
    """Render Shipped, Major projects, Early ML projects and Building now subsections in order, omitting empty ones."""
    blocks: list[str] = []
    for section, heading in _SECTION_HEADINGS:
        table = render_section(section, configs, repo_data)
        if table:
            blocks.append(f"{heading}\n\n{table}")
    return "\n\n".join(blocks)


def splice(readme_text: str, generated: str) -> str:
    """Replace only the content between the projects markers in readme_text.

    Normalizes the spliced output to end with a single LF newline (adding one
    if missing and collapsing extra trailing newlines), and assumes LF line
    endings (as produced by Path.read_text() universal-newline translation).
    """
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


def _github_headers(token: str | None) -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{GITHUB_OWNER}-readme-generator",
        "X-GitHub-Api-Version": GITHUB_API_VERSION,
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _get_json(
    url: str,
    headers: Mapping[str, str],
    *,
    allow_404: bool = False,
) -> dict[str, Any] | None:
    req = urllib.request.Request(url, headers=dict(headers), method="GET")
    for attempt in range(MAX_5XX_RETRIES + 1):
        try:
            with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT_SECONDS) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
                if not isinstance(payload, dict):
                    raise TypeError(f"Expected JSON object from {url}")
                return payload
        except urllib.error.HTTPError as exc:
            code = exc.code
            exc.close()
            if allow_404 and code == 404:
                return None
            if 500 <= code < 600 and attempt < MAX_5XX_RETRIES:
                time.sleep(RETRY_BACKOFF_SECONDS * (attempt + 1))
                continue
            raise RuntimeError(
                f"GitHub API request failed with HTTP {code} for {url}"
            ) from exc
    return None


def fetch_repo_data(
    configs: Sequence[ProjectConfig],
    *,
    token: str | None = None,
) -> dict[str, dict[str, Any]]:
    """Fetch repository metadata and latest release for building configs from GitHub."""
    headers = _github_headers(token)
    data: dict[str, dict[str, Any]] = {}
    for cfg in configs:
        if cfg.section != "building":
            continue
        repo_url = f"{GITHUB_API_BASE}/repos/{GITHUB_OWNER}/{cfg.repo}"
        release_url = f"{repo_url}/releases/latest"
        repo_json = _get_json(repo_url, headers)
        release_json = _get_json(release_url, headers, allow_404=True)
        data[cfg.repo] = {"repo": repo_json, "release": release_json}
    return data


def load_fixture(path: str | Path) -> dict[str, dict[str, Any]]:
    """Load offline repository and release data from a JSON fixture file."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise TypeError(
            "Offline fixture JSON root must be an object keyed by repo name"
        )
    return raw


def _redact_token(message: str, token: str | None) -> str:
    if token:
        return message.replace(token, "***")
    return message


def _atomic_write_text(path: Path, content: str) -> None:
    """Write content to path atomically via a same-directory temporary file."""
    tmp_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            "w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as tmp:
            tmp_path = tmp.name
            tmp.write(content)
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(tmp_path, path)
    except BaseException:
        if tmp_path is not None:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
        raise


def build_parser() -> argparse.ArgumentParser:
    """Create CLI argument parser."""
    parser = argparse.ArgumentParser(
        description="Update the projects section in README.md from projects.json.",
    )
    parser.add_argument(
        "--offline",
        metavar="FIXTURE",
        help="Read GitHub repository data from an offline JSON fixture instead of calling the API.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Exit 1 if README.md would change without modifying it.",
    )
    parser.add_argument(
        "--readme",
        default="README.md",
        help="Path to the README file to update (default: README.md).",
    )
    parser.add_argument(
        "--config",
        default="projects.json",
        help="Path to the projects config file (default: projects.json).",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point returning 0 on success, 1 on check diff, 2 on error."""
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    token = os.environ.get("GITHUB_TOKEN") or None

    try:
        configs = load_config(args.config)
        readme_path = Path(args.readme)
        original_readme = readme_path.read_text(encoding="utf-8")

        if args.offline:
            repo_data: Mapping[str, Mapping[str, Any]] = load_fixture(args.offline)
        else:
            repo_data = fetch_repo_data(configs, token=token)

        generated = render_projects(configs, repo_data)
        updated_readme = splice(original_readme, generated)

        if args.check:
            return 1 if updated_readme != original_readme else 0

        if updated_readme != original_readme:
            _atomic_write_text(readme_path, updated_readme)
        return 0
    except Exception as exc:  # noqa: BLE001
        safe_msg = _redact_token(str(exc), token)
        print(f"error: {safe_msg}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
