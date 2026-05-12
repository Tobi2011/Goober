# ADR 004 — Markdown Files as Kitchen Source of Truth

## Status
Accepted

## Context
Kitchen agent needs to track pantry inventory, shopping list, and saved recipes.
These could live entirely in the database or entirely in markdown files.

## Decision
Markdown files are the source of truth for kitchen data.
The database logs changes (pantry_history, shopping_history) but the agent reads/writes .md files.

## Files
- kitchen/workspace/PANTRY.md — current inventory
- kitchen/workspace/SHOPPING.md — items needed
- kitchen/workspace/RECIPES.md — saved favorites
- kitchen/workspace/EQUIPMENT.md — kitchen tools

## Reasons
- Human readable without any tooling — open the file and see the pantry
- Easy to manually edit when agent makes mistakes
- Agent can read and write with simple file tools
- Git tracks all changes automatically
- No schema migration needed when structure changes

## Consequences
- Agent must always read the file before responding — never assume contents
- File write conflicts possible if two sessions write simultaneously (rare, single user)
- DB history provides audit trail even though files are source of truth
