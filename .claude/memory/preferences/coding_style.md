---
name: Coding Style Preferences
description: Naming conventions, file structure, and code patterns for this project
type: user
---

## Environment

- **Always use pipenv — never install dependencies globally**
  - Create env with: `PIPENV_VENV_IN_PROJECT=1 pipenv install --dev`
  - Run commands with: `pipenv run <command>`
  - `Pipfile` + `Pipfile.lock` are the source of truth (not `requirements.txt`)
- **Always add `.venv/` to `.gitignore`** (pipenv creates `.venv` in project when `PIPENV_VENV_IN_PROJECT=1`)
- **Always pin dependency versions** in `Pipfile`

## Security

- **Never commit secrets** — API keys, passwords, tokens, connection strings
- **Always use a `.env` file** for secrets and add it to `.gitignore` immediately
- **Always provide a `.env.example`** with placeholder values (`GROQ_API_KEY=`, `GITHUB_TOKEN=`)
- **Before every commit:** scan staged files for hardcoded secrets

## Naming
- **Variables/functions:** snake_case
- **Classes:** PascalCase
- **Files:** snake_case.py
- **Constants:** UPPER_SNAKE_CASE

## File Structure
- One clear responsibility per file
- Group by feature/domain, not by type
- Keep files under ~200 lines

## Error Handling
- Validate at system boundaries only (user input, external API responses)
- Raise specific exceptions, not generic ones
- Return meaningful error messages to users

## Code Patterns
- No magic numbers — use named constants
- Functions do ONE thing
- No commented-out code in commits
- No TODO comments in commits — create a plan step instead

## What to Avoid
- Premature abstraction
- Speculative "we might need this later" code
- Hardcoded API keys or URLs
