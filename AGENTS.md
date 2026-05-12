# AGENTS.md — Goober Platform

## Working Directory
- Always work in /home/gooby/repos/goober-platform
- Never use /testbed or any other path
- Server username: gooby, hostname: goober
- Never assume you are in a container or sandbox
- If unsure of current directory, run pwd first

## Platform Overview
Goober is a privacy-first local AI platform running on Ubuntu 26.04.
All inference is local through Ollama. No cloud APIs for inference or search.

### Apps
| App | Port | Purpose |
|-----|------|---------|
| sysadmin | 8000 | Server monitoring dashboard, LAN only |
| kitchen | 8001 | Kitchen assistant, shareable with family |

### Infrastructure
| Service | Address | Purpose |
|---------|---------|---------|
| Ollama | http://localhost:11434 | Local LLM inference |
| SearXNG | http://localhost:8888 | Private web search |
| SQLite | /home/gooby/repos/goober-platform/data/goober.db | Database |

## Architecture Rules — Never Break These
- All inference through Ollama at http://localhost:11434
- All web search through SearXNG at http://localhost:8888
- No external API calls except Ubuntu CVE feeds for security scanning
- sysadmin and kitchen are process-isolated — never import across apps
- Both apps import from core/ only — never from each other
- Secrets live in .env only — never hardcode credentials
- New endpoints always go through auth middleware
- Always use parameterized queries — never string-format SQL

## Code Standards
- Python 3.12+ with type hints on all functions and return values
- Async/await for all IO operations (database, HTTP, file reads)
- Docstrings on all functions and classes — brief, one paragraph max
- No verbose inline comments — code should be self-explanatory
- Max function length: 40 lines — split into helpers if longer
- PEP 8 compliant, max line length 88 characters
- Use logging module always — never print() for application output
- Log at appropriate levels: DEBUG for detail, INFO for events, WARNING for issues, ERROR for failures

## What You Can Touch
- All Python application code
- All markdown documentation files
- .env file
- opencode.json and AGENTS.md
- systemd service files in systemd/
- scripts/

## Security Rules for Code
- Never log secrets, passwords, API keys, or tokens
- Never expose Ollama (11434) or SearXNG (8888) beyond localhost
- Never disable SSL verification even for local services
- Bash tool: never run rm -rf, never modify /etc/ssh config
- New firewall rules require explicit human approval
- Auth middleware must be applied before any route handler

## Adding a New App
Follow the schema in CONTRIBUTING.md exactly.
Every new app needs:
- main.py following the standard template
- requirements.txt
- /health endpoint
- systemd service file
- Entry in scripts/healthcheck.sh
- Entry in ARCHITECTURE.md services table

## File Paths Reference
```
/home/gooby/repos/goober-platform/
├── core/                    # Shared library — import from here only
├── sysadmin/                # Sysadmin app — port 8000
├── kitchen/                 # Kitchen app — port 8001
├── data/goober.db           # SQLite database
├── scripts/healthcheck.sh   # Live health checks
└── .env                     # Secrets — never commit
```
