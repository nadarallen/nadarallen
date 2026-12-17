# Hi, I'm Allen Salmo

B.Tech Computer Science student (graduating **May 2027**), open to **remote** roles and internships in
**backend**, **full-stack** and **security** engineering. I'm most interested in backend systems, application
security and DevOps: building services that are tested, observable and safe by default.

[LinkedIn](https://www.linkedin.com/in/allen-salmo/) · [Email](mailto:allensalmo@outlook.com)

[![Buy me a coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-support-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/allensalmo)

## Tech I've used in my repositories

- **Languages:** Python, JavaScript, TypeScript, Rust
- **Backend:** Flask, Express.js, Node.js, Next.js (App Router), Socket.IO
- **Frontend:** React (Vite), Redux Toolkit, Tailwind CSS
- **Data:** MongoDB / Mongoose, Redis, Amazon DynamoDB, Amazon S3
- **Testing & tooling:** pytest + moto, Node test runner + Supertest, Vitest, Cargo test, Docker, Nginx, GitHub Actions
- **Security practice:** Argon2id password hashing, RBAC, CSRF/SSRF protection, input sanitisation, rate limiting
- **Learning now (via the projects below):** Go, PostgreSQL + pgvector, Prometheus, SARIF

## Projects

Shipped work and projects I'm building in the open — each README says plainly what works so far.

<!-- projects:start -->
### Shipped

| Project | What it does | Stack |
|---|---|---|
| [Text_Distance_Rust](https://github.com/nadarallen/Text_Distance_Rust) | Rust port of the Python `textdistance` library with 30 sequence-distance algorithms, CLI, unit and integration tests, and a Python differential-fuzzing harness; team project ([Demo](https://text-distance-rust.vercel.app)) | Rust, Python |
| [My-Blog](https://github.com/nadarallen/My-Blog) | Flask blogging and discussion platform on DynamoDB and S3 with role-based access control, Argon2id hashing, CSRF/SSRF protections, pytest suite, and Docker/Nginx configs | Python, Flask, DynamoDB, S3 |
| [tea-social-mern](https://github.com/nadarallen/tea-social-mern) | Full-stack MERN social media app with posts, stories, reels, real-time chat and admin moderation, built as a Wipro training capstone | React, Express, MongoDB, Socket.IO |
| [Etamax2026](https://github.com/nadarallen/Etamax2026) | Event registration platform for college's Etamax 2026 fest with Upstash Redis rate limiting, Razorpay payments, and admin dashboards, built with a four-person team ([Demo](https://etamax2026.in)) | Next.js, MongoDB, Redis |

### Building now

| Project | What it will be | Stack | Status |
|---|---|---|---|
| [hostpulse](https://github.com/nadarallen/hostpulse) | Single static binary that monitors a Linux host, its Docker containers and endpoints, with Prometheus metrics, a Grafana dashboard and a check CLI | Go | [released v0.1.0](https://github.com/nadarallen/hostpulse/releases/tag/v0.1.0) |
| [websec-audit](https://github.com/nadarallen/websec-audit) | Passive web-security posture auditor CLI: headers, CSP, HSTS, CORS, cookies, TLS; table, JSON and SARIF output for CI | Rust | in progress |
| [pinhttpx](https://github.com/nadarallen/pinhttpx) | SSRF-safe httpx transports and clients: validate every resolved IP, pin the connection against DNS rebinding, re-check redirects | Python | in progress |
| [envguard](https://github.com/nadarallen/envguard) | Zero-dependency CLI + library that validates `.env` files against a typed schema and catches drift and leaked secrets | TypeScript | planning |
| [ratelimitd](https://github.com/nadarallen/ratelimitd) | Distributed rate limiter: token bucket, GCRA and sliding-window log over in-memory or Redis (atomic Lua), HTTP/gRPC APIs | Go | in progress |
| [ragdesk](https://github.com/nadarallen/ragdesk) | Self-hostable chat-with-your-docs API with hybrid search, cited answers, eval in CI and free-tier LLM budget guards | Python, FastAPI, pgvector | planning |
| [ctf-arena](https://github.com/nadarallen/ctf-arena) | Lightweight Jeopardy-style CTF platform for college clubs: hashed flags, rate limiting, live SSE scoreboard, YAML challenge import | Next.js, PostgreSQL | planning |
| [pulseboard](https://github.com/nadarallen/pulseboard) | Status page and incident tracker: uptime checks, incident timelines and Prometheus Alertmanager ingest | Next.js, PostgreSQL | planning |
<!-- projects:end -->
