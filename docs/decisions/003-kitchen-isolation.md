# ADR 003 — Kitchen App Isolation

## Status
Accepted

## Context
Kitchen app will be accessible by family members, not just the server owner.
Sysadmin app has execution privileges on the server.

## Decision
Kitchen runs as a completely separate process from sysadmin.
Kitchen has no access to sysadmin code, tools, database tables, or execution capabilities.
Kitchen auth is PIN-based and separate from sysadmin JWT auth.

## Reasons
- Family access to kitchen must never become a path to server control
- Kitchen agent has no exec tools — read/write/web only
- Different auth systems prevent credential overlap
- If kitchen is ever exposed externally, sysadmin remains LAN-only

## Consequences
- Kitchen cannot call sysadmin APIs
- Kitchen has its own auth middleware and session management
- Kitchen workspace files (PANTRY.md etc) are owned by kitchen only
