# Product Requirements Document
**Project:** RepoScout
**Created:** 2026-04-14

## Overview
**Problem:** Developers landing on an unfamiliar GitHub repo have no quick way to understand what it does, what tech it uses, or whether it's worth their time — without reading the entire README and digging through files.
**Target Users:** Software engineers and developers (including bootcamp students and engineers evaluating OSS libraries) who want a fast, AI-powered repo summary before diving in.
**Mission:** A web app that helps developers instantly understand any public GitHub repository by summarizing its README, detecting its tech stack, and generating AI-powered qualitative insights.

## MVP Scope

### In Scope
- README summarization via Groq/Llama 3.3
- Tech stack detection from GitHub API language stats and file heuristics
- AI-generated qualitative insights about the repo
- Single-page Streamlit UI: paste URL → click Analyze → see report

### Out of Scope (V1)
- User authentication or accounts
- Repo search/discovery by topic or keyword
- Side-by-side repo comparison
- History or saved reports
- Private repo support
- CI/CD integration

## Core Features

### Feature 1: README Summarization
**Description:** Fetches the repo's README via GitHub API, sends it to Groq (Llama 3.3 70B), and returns a concise plain-English summary.
**User Story:** As a developer, I want a 3-5 sentence plain-English summary of a repo's README so that I can quickly understand what the project does without reading the full document.
**Acceptance Criteria:**
- [ ] App fetches README content from the GitHub API for a given repo URL
- [ ] LLM generates a 3-5 sentence summary of the README
- [ ] Summary is displayed in the UI within the report card
- [ ] If no README exists, a graceful fallback message is shown

### Feature 2: Tech Stack Detection
**Description:** Uses GitHub API language statistics and file tree heuristics (e.g., presence of `package.json`, `requirements.txt`, `Dockerfile`) to list the detected languages, frameworks, and tools.
**User Story:** As a developer, I want to see the tech stack of a repo at a glance so that I can quickly assess whether it uses technologies I know or care about.
**Acceptance Criteria:**
- [ ] GitHub API language stats are fetched and displayed as a list or visual breakdown
- [ ] File tree is scanned for known config files (requirements.txt, package.json, Dockerfile, etc.)
- [ ] Detected tools/frameworks are listed alongside languages
- [ ] Results are shown in the report card

### Feature 3: AI-Generated Insights
**Description:** Combines repo metadata (stars, forks, last commit date, open issues) and README content to prompt the LLM for a qualitative assessment of the repo.
**User Story:** As a developer, I want an AI-generated assessment of a repo's quality and character so that I can decide whether it's worth using, contributing to, or studying.
**Acceptance Criteria:**
- [ ] Repo metadata (stars, forks, open issues, last pushed date) is fetched from GitHub API
- [ ] LLM generates 2-4 insight bullets (e.g., "Well-maintained — last commit 3 days ago", "Beginner-friendly based on README tone", "Production-grade: 2k+ stars and active issue tracker")
- [ ] Insights are displayed in the report card alongside summary and tech stack

## Success Criteria
- [ ] User can paste any valid public GitHub repo URL and receive a complete report in under 15 seconds
- [ ] All 3 features (summary, tech stack, insights) render correctly on the demo
- [ ] App handles invalid URLs and missing READMEs gracefully without crashing

## Implementation Phases

**Phase 1 — Foundation:** Project setup, `.env` config, GitHub API integration (fetch README, language stats, repo metadata), display raw data in Streamlit skeleton

**Phase 2 — AI Layer:** Groq SDK integration, README summarization prompt, AI insights prompt, wire results into the Streamlit report card UI

**Phase 3 — UI Polish:** Styled report card layout, loading spinners, error handling (invalid URL, API rate limits, missing README)

## Architecture Notes
**Tech Stack:**
- Python 3.11+
- Streamlit (UI + app logic — no separate backend)
- PyGitHub + GitHub REST API (repo data)
- Groq Python SDK + Llama 3.3 70B (AI features)
- python-dotenv (secret management)
- pytest (testing)
- ruff (linting)

**Key Decisions:**
- No FastAPI: Streamlit handles the full stack for demo purposes — eliminates API layer complexity
- GitHub token loaded from `.env` for higher rate limits (5000 req/hr vs 60 unauthenticated)
- All LLM calls go through Groq's free tier — no OpenAI dependency
