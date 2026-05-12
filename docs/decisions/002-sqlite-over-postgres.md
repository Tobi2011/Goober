# ADR 002 — SQLite Over Postgres

## Status
Accepted

## Context
The platform needs a database for metrics, agent history, recipes, network devices, and security events.

## Decision
SQLite via aiosqlite. Single file at data/goober.db.

## Reasons
- Single user, single server — no concurrent write contention
- No separate database process to manage or monitor
- Backup is a file copy — trivially simple
- aiosqlite gives full async support
- Easy to inspect with any SQLite browser
- Can migrate to Postgres later if needed with minimal schema changes

## Consequences
- Not suitable if platform ever needs multiple concurrent writers
- File must be backed up as part of server backup strategy
- WAL mode should be enabled for better read/write concurrency
