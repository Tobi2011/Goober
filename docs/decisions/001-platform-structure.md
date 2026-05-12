# ADR 001 — Platform Structure: Isolated Apps with Shared Core

## Status
Accepted

## Context
Goober platform needs to run multiple AI-powered apps on a single server.
The first two apps are sysadmin (server monitoring) and kitchen (food assistant).
Kitchen will be shared with family members. Sysadmin has execution privileges on the server.

## Decision
Option B — separate FastAPI processes per app, shared core library.
Each app runs on its own port with its own systemd service.
All shared code lives in core/ and is installed as a local Python package.

## Reasons
- Kitchen and sysadmin have completely different security requirements
- A bug or exploit in kitchen must not have any path to sysadmin tools
- Process isolation is a real security boundary, not just a logical one
- Adding future apps is a new folder + service, not a refactor
- Each app can be restarted independently without affecting others

## Consequences
- Slightly more boilerplate per app (each needs its own main.py, requirements.txt)
- core/ changes affect all apps — be careful with breaking changes
- Each app gets its own port (8000, 8001, 8002...)
