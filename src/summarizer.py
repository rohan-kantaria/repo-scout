from src.groq_client import chat

MAX_README_CHARS = 12_000
MIN_README_CHARS = 50

SYSTEM_PROMPT = (
    "You are a technical documentation expert. Your job is to summarize GitHub "
    "README files in clear, plain English for software developers. Be concise and accurate."
)

SUMMARIZE_TEMPLATE = """Please summarize the following GitHub repository README in 3-5 sentences.
Focus on: what the project does, who it is for, and any notable features.
Do not invent information that is not in the README.

README:
{readme}
"""


def summarize_readme(readme: str | None) -> str:
    """Generate a 3-5 sentence summary of a repo's README using Groq/Llama.

    Returns a fallback message if the README is missing or too short.
    """
    if not readme or len(readme.strip()) < MIN_README_CHARS:
        return "No README available for this repository — summary cannot be generated."

    truncated = readme[:MAX_README_CHARS]
    user_message = SUMMARIZE_TEMPLATE.format(readme=truncated)
    return chat(system=SYSTEM_PROMPT, user=user_message)
