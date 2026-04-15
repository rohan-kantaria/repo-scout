from src.groq_client import chat

MAX_README_CHARS = 4_000

SYSTEM_PROMPT = (
    "You are an expert software engineer evaluating GitHub repositories. "
    "Generate concise, accurate qualitative insights based on the data provided. "
    "Do not invent statistics. Respond with exactly 2-4 bullet points starting with '- '."
)

INSIGHTS_TEMPLATE = """Analyze this GitHub repository and provide 2-4 qualitative insight bullets.
Consider: activity level, community health, documentation quality, and likely use cases.

Repository: {full_name}
Description: {description}
Stars: {stars:,} | Forks: {forks:,} | Open Issues: {open_issues:,}
Last pushed: {pushed_at}

README excerpt:
{readme_excerpt}

Respond with 2-4 bullet points starting with '- '. Be specific and grounded in the data above.
"""


def generate_insights(metadata: dict, readme: str | None) -> list[str]:
    """Generate 2-4 qualitative insight bullets about a GitHub repo.

    Returns a list of insight strings (without the leading '- ').
    """
    readme_excerpt = (readme or "")[:MAX_README_CHARS]

    user_message = INSIGHTS_TEMPLATE.format(
        full_name=metadata["full_name"],
        description=metadata.get("description") or "No description provided.",
        stars=metadata["stars"],
        forks=metadata["forks"],
        open_issues=metadata["open_issues"],
        pushed_at=str(metadata["pushed_at"])[:10],
        readme_excerpt=readme_excerpt or "No README available.",
    )

    response = chat(system=SYSTEM_PROMPT, user=user_message)

    # Parse bullet lines — strip leading "- " or "* "
    bullets = []
    for line in response.splitlines():
        line = line.strip()
        if line.startswith("- "):
            bullets.append(line[2:].strip())
        elif line.startswith("* "):
            bullets.append(line[2:].strip())
        elif line and bullets:
            # continuation of previous bullet
            bullets[-1] += " " + line

    return bullets if bullets else [response.strip()]
