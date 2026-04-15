# src/error_handler.py
from github import GithubException


def classify_github_error(exc: GithubException) -> str:
    """Return a human-readable error message for a GithubException."""
    status = getattr(exc, "status", None)

    if status == 404:
        return (
            "Repository not found. Check the URL is correct and the repo is public. "
            "Private repositories are not supported."
        )
    if status == 403:
        return (
            "GitHub API rate limit exceeded or access forbidden. "
            "Set a GITHUB_TOKEN in your .env file to increase your rate limit (5,000 req/hr). "
            "If you already have a token, wait 60 minutes and try again."
        )
    if status == 401:
        return (
            "GitHub authentication failed. Your GITHUB_TOKEN may be invalid or expired. "
            "Check your .env file."
        )
    return f"GitHub API error (HTTP {status}): {exc}"


def classify_value_error(exc: ValueError) -> str:
    """Return a human-readable error message for a URL ValueError."""
    return (
        f"Invalid GitHub URL. Please paste a URL like: https://github.com/owner/repo\n"
        f"Detail: {exc}"
    )
