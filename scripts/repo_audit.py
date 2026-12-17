"""Audit public GitHub repositories for hygiene issues in read-only mode.

Offline fixture format (JSON object):
{
  "repos": [
    {
      "name": "<repo>",
      "html_url": "https://github.com/nadarallen/<repo>",
      "description": "..." | null,
      "fork": false,
      "archived": false,
      "topics": ["..."],
      "license": {"key": "mit", "name": "MIT License", "spdx_id": "MIT"} | null,
      "pushed_at": "2026-12-01T00:00:00Z",
      "private": false
    }
  ],
  "pinned": ["<repo>"] | null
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
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

GITHUB_OWNER = "nadarallen"
GITHUB_API_BASE = "https://api.github.com"
GITHUB_GRAPHQL_URL = "https://api.github.com/graphql"
GITHUB_API_VERSION = "2022-11-28"
REQUEST_TIMEOUT_SECONDS = 10
MAX_5XX_RETRIES = 2
RETRY_BACKOFF_SECONDS = 0.25
STALE_DAYS = 365
DEFAULT_OUTPUT = "docs/repo-hygiene.md"
_PER_PAGE = 100
_PINNED_REPOS_QUERY = """query($login: String!) {
  user(login: $login) {
    pinnedItems(first: 6, types: REPOSITORY) {
      nodes {
        ... on Repository {
          name
        }
      }
    }
  }
}"""


def _github_headers(token: str | None) -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{GITHUB_OWNER}-repo-audit",
        "X-GitHub-Api-Version": GITHUB_API_VERSION,
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _request_json(
    url: str,
    headers: Mapping[str, str],
    *,
    method: str = "GET",
    body: Mapping[str, Any] | None = None,
) -> Any:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req_headers = dict(headers)
    if data is not None:
        req_headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url, data=data, headers=req_headers, method=method)
    for attempt in range(MAX_5XX_RETRIES + 1):
        try:
            with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT_SECONDS) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            code = exc.code
            exc.close()
            if 500 <= code < 600 and attempt < MAX_5XX_RETRIES:
                time.sleep(RETRY_BACKOFF_SECONDS * (attempt + 1))
                continue
            raise RuntimeError(
                f"GitHub API request failed with HTTP {code} for {url}"
            ) from exc
    return None


def fetch_public_repos(
    owner: str = GITHUB_OWNER,
    *,
    token: str | None = None,
) -> list[dict[str, Any]]:
    """Fetch all public repositories for owner via read-only REST GET calls."""
    headers = _github_headers(token)
    repos: list[dict[str, Any]] = []
    page = 1
    while True:
        url = (
            f"{GITHUB_API_BASE}/users/{owner}/repos"
            f"?type=public&per_page={_PER_PAGE}&sort=full_name&page={page}"
        )
        payload = _request_json(url, headers, method="GET")
        if not isinstance(payload, list):
            raise TypeError(f"Expected JSON list from {url}")
        for item in payload:
            if isinstance(item, Mapping) and not item.get("private"):
                repos.append(dict(item))
        if len(payload) < _PER_PAGE:
            break
        page += 1
    return repos


def fetch_pinned_repos(
    owner: str = GITHUB_OWNER,
    *,
    token: str | None = None,
) -> set[str] | None:
    """Fetch pinned repo names via a single read-only GraphQL query, or None without token."""
    if not token:
        return None
    if re.search(r"\bmutation\b", _PINNED_REPOS_QUERY, re.IGNORECASE):
        raise ValueError("Refusing to execute GraphQL mutation")

    payload = _request_json(
        GITHUB_GRAPHQL_URL,
        _github_headers(token),
        method="POST",
        body={"query": _PINNED_REPOS_QUERY, "variables": {"login": owner}},
    )
    if not isinstance(payload, Mapping):
        raise TypeError("Expected JSON object from GraphQL API")
    if payload.get("errors"):
        raise RuntimeError(f"GitHub GraphQL error: {payload['errors']}")

    user_data = (payload.get("data") or {}).get("user")
    if not isinstance(user_data, Mapping):
        raise TypeError(f"GitHub GraphQL response missing user for {owner!r}")
    nodes = (user_data.get("pinnedItems") or {}).get("nodes") or []
    if not isinstance(nodes, list):
        raise TypeError("Expected pinnedItems.nodes to be a list")
    return {
        node["name"]
        for node in nodes
        if isinstance(node, Mapping) and isinstance(node.get("name"), str)
    }


def load_fixture(path: str | Path) -> tuple[list[dict[str, Any]], set[str] | None]:
    """Load offline repository and optional pinned data from a JSON fixture."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, Mapping):
        raise TypeError("Offline fixture JSON root must be an object")
    repos_raw = raw.get("repos")
    if not isinstance(repos_raw, list) or not all(
        isinstance(item, Mapping) for item in repos_raw
    ):
        raise TypeError("Offline fixture 'repos' must be a list of repository objects")

    pinned_raw = raw.get("pinned")
    if pinned_raw is None:
        return [dict(item) for item in repos_raw], None
    if not isinstance(pinned_raw, list) or not all(
        isinstance(name, str) for name in pinned_raw
    ):
        raise TypeError(
            "Offline fixture 'pinned' must be a list of repository names or null"
        )
    return [dict(item) for item in repos_raw], set(pinned_raw)


def _escape_cell(text: str) -> str:
    return " ".join(text.splitlines()).replace("|", "\\|")


def _parse_iso_datetime(value: object) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.strip())
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=UTC)


def _is_stale(pushed_at: object, now: datetime) -> bool:
    pushed_dt = _parse_iso_datetime(pushed_at)
    if pushed_dt is None:
        return False
    return (now - pushed_dt) >= timedelta(days=STALE_DAYS)


def _license_label(license_obj: object) -> str:
    if not isinstance(license_obj, Mapping):
        return ""
    spdx = license_obj.get("spdx_id")
    if isinstance(spdx, str) and spdx.strip() and spdx != "NOASSERTION":
        return spdx.strip()
    for field in ("name", "key"):
        val = license_obj.get(field)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return ""


def propose_action(
    repo: Mapping[str, Any],
    *,
    pinned: bool | None,
    now: datetime,
) -> str:
    """Propose a hygiene action using only public repository metadata."""
    is_fork = bool(repo.get("fork"))
    is_archived = bool(repo.get("archived"))
    has_desc = bool(str(repo.get("description") or "").strip())

    if is_fork or is_archived:
        return "unpin" if pinned is True else "keep"

    actions: list[str] = []
    if pinned is True and not has_desc:
        actions.append("unpin")

    if not has_desc and _is_stale(repo.get("pushed_at"), now):
        actions.append("archive")
    else:
        if not has_desc:
            actions.append('describe: "..."')
        topics = repo.get("topics")
        if not isinstance(topics, list) or not topics:
            actions.append("add topics")
        if not _license_label(repo.get("license")):
            actions.append("add LICENSE (MIT?)")

    return "; ".join(actions) if actions else "keep"


def render_report(
    repos: Sequence[Mapping[str, Any]],
    pinned_names: set[str] | None,
    *,
    owner: str = GITHUB_OWNER,
    now: datetime | None = None,
) -> str:
    """Render the Markdown repository hygiene report."""
    effective_now = now if now is not None else datetime.now(UTC)
    public_repos = sorted(
        (r for r in repos if not r.get("private")),
        key=lambda r: str(r.get("name") or "").lower(),
    )
    fork_count = sum(1 for r in public_repos if r.get("fork"))
    pinned_note = (
        "unknown (set GITHUB_TOKEN to check pinned repositories)"
        if pinned_names is None
        else f"checked ({len(pinned_names)} pinned)"
    )

    lines = [
        f"# Repository Hygiene Report (`{owner}`)",
        "",
        (
            "This report only proposes changes from public repository metadata. "
            "Nothing is applied without the owner's approval per row."
        ),
        "",
        f"- Public repositories: {len(public_repos)} ({fork_count} forks)",
        f"- Pinned status: {pinned_note}",
        "",
        "| Repo | Description | Topics | Licence | Last push | Pinned? | Proposed action |",
        "|---|---|---|---|---|---|---|",
    ]

    for repo in public_repos:
        name = str(repo.get("name") or "")
        raw_url = repo.get("html_url")
        repo_url = (
            raw_url
            if isinstance(raw_url, str) and raw_url.startswith("https://")
            else f"https://github.com/{owner}/{name}"
        )
        markers = [
            label
            for flag, label in (("fork", "fork"), ("archived", "archived"))
            if repo.get(flag)
        ]
        marker_suffix = f" ({', '.join(markers)})" if markers else ""
        repo_cell = f"[{_escape_cell(name)}]({repo_url}){marker_suffix}"

        desc = str(repo.get("description") or "").strip()
        desc_cell = _escape_cell(desc) if desc else "(none)"

        topics_raw = repo.get("topics")
        topics = (
            [str(t).strip() for t in topics_raw if str(t).strip()]
            if isinstance(topics_raw, list)
            else []
        )
        topics_cell = _escape_cell(", ".join(topics)) if topics else "(none)"

        lic = _license_label(repo.get("license"))
        lic_cell = _escape_cell(lic) if lic else "(none)"

        pushed_dt = _parse_iso_datetime(repo.get("pushed_at"))
        pushed_cell = pushed_dt.date().isoformat() if pushed_dt else "(none)"

        pinned_flag: bool | None = (
            None if pinned_names is None else (name in pinned_names)
        )
        pinned_cell = (
            "unknown" if pinned_flag is None else ("yes" if pinned_flag else "no")
        )
        action_cell = _escape_cell(
            propose_action(repo, pinned=pinned_flag, now=effective_now)
        )

        lines.append(
            f"| {repo_cell} | {desc_cell} | {topics_cell} | {lic_cell} "
            f"| {pushed_cell} | {pinned_cell} | {action_cell} |"
        )

    return "\n".join(lines) + "\n"


def _redact_token(message: str, token: str | None) -> str:
    return message.replace(token, "***") if token else message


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
        description="Generate a read-only GitHub repository hygiene report.",
    )
    parser.add_argument(
        "--offline",
        metavar="FIXTURE",
        help="Read repository data from an offline JSON fixture instead of calling the API.",
    )
    parser.add_argument(
        "--output",
        default=DEFAULT_OUTPUT,
        help=f"Output Markdown path (default: {DEFAULT_OUTPUT}).",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point returning 0 on success and 2 on error."""
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    token = os.environ.get("GITHUB_TOKEN") or None

    try:
        if args.offline:
            repos, pinned_names = load_fixture(args.offline)
        else:
            repos = fetch_public_repos(GITHUB_OWNER, token=token)
            pinned_names = fetch_pinned_repos(GITHUB_OWNER, token=token)

        report = render_report(repos, pinned_names)
        _atomic_write_text(Path(args.output), report)
        return 0
    except Exception as exc:  # noqa: BLE001
        safe_msg = _redact_token(str(exc), token)
        print(f"error: {safe_msg}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
