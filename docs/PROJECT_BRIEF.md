# Project brief: nadarallen (GitHub profile README)

- **Purpose:** turn `github.com/nadarallen` into a landing page that a recruiter or maintainer understands in about 30 seconds: who Allen is, what he is looking for, what he has shipped, and what he is building now. Every claim on it must be true and checkable.
- **Priority:** high (set by the user on 2026-12-16). The user is holding job applications until the portfolio and tailored resumes are ready, so this page has to be ready before applications resume.
- **Users:** recruiters and hiring managers for remote backend, full-stack and security roles and internships; open-source maintainers reviewing his first PRs; peers.
- **Deliverables:**
  1. A redesigned `README.md`: header, what I'm looking for, highlights, featured projects, tech stack, contact.
  2. A generated "projects" section that stays honest as the portfolio repos move from planning to released. A small stdlib Python script plus a scheduled GitHub Action regenerate it from the GitHub API.
  3. A repo-hygiene report: descriptions, topics, licences, and archive candidates for the user's other public repos. It is applied only item by item, with the user's approval.
  4. A checklist of manual profile actions that GitHub exposes no API for: pinned repos, avatar, and the display name if the user wants it changed.
- **Stack:** Markdown; Python 3.12 stdlib for the generator; GitHub Actions. No runtime dependencies. Dev tools are `ruff` (via `uvx`) and `actionlint`.
- **Out of scope:** a personal website, third-party tracking widgets, paid services, contribution-graph gimmicks, and auto-following or any engagement automation.
- **Constraints:** free only. Nothing fabricated: every fact comes from the user's resume or a public repo, and is confirmed by the user before publishing. No personal data beyond what the user approves (no phone number). The README is public the moment it is pushed, so every push needs the user's OK.
- **Inputs:** the current README; the private audit `~/.config/jobagent/career/github-and-oss.md` (never commit it); the private facts draft `~/.config/jobagent/career/github-profile-facts.md` (never commit it; the user confirms it, then only confirmed lines go into the README).
