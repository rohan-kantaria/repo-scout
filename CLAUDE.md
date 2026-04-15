# RepoScout

A Streamlit app that gives you instant AI-powered insights on any public GitHub repository — paste a URL, get a summary, tech stack, and qualitative analysis in seconds.

## Commands
| Command | Purpose |
|---------|---------|
| `/create-prd` | Interview → PRD + project setup |
| `/plan-feature` | Generate implementation plans from PRD |
| `/execute <plan-file>` | TDD step-by-step execution of a plan |
| `/test [path]` | Run tests and triage failures |
| `/commit [message]` | Stage and commit with conventional message |
| `/review [plan-file]` | Review implementation against plan + PRD |
| `/prime` | Load project context at session start |
| `/commands` | Show command reference |

## Tech Stack
- **Language:** Python 3.13
- **Framework:** Streamlit (UI + app logic, no separate backend)
- **LLM:** Groq Python SDK + Llama 3.3 70B
- **GitHub data:** PyGitHub + GitHub REST API
- **Testing:** pytest
- **Linter:** ruff
- **Package manager:** pipenv (`Pipfile` + `Pipfile.lock`)

## Key Directories
- `src/` — application source code
- `tests/` — test files (mirror src/ structure)
- `.agents/plans/` — implementation plans
- `.claude/` — Claude Code config and memory
- `.claude/PRD.md` — product requirements

## Test Command
```
pipenv run pytest tests/ -v --tb=short
```

## Lint Command
```
pipenv run ruff check . --fix
```

## Setup
```
PIPENV_VENV_IN_PROJECT=1 pipenv install --dev
```

## Naming Convention
- snake_case for files, functions, and variables
- PascalCase for classes
- UPPER_SNAKE_CASE for constants

## Commit Style
Conventional Commits: `feat:` / `fix:` / `docs:` / `test:` / `refactor:` / `chore:`
