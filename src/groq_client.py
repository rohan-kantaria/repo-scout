import os
from groq import Groq

MODEL = "llama-3.3-70b-versatile"
MAX_TOKENS = 1024


def chat(system: str, user: str, model: str = MODEL, max_tokens: int = MAX_TOKENS) -> str:
    """Send a chat completion request to Groq and return the response text.

    Raises EnvironmentError if GROQ_API_KEY is not set.
    """
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "GROQ_API_KEY is not set. Add it to your .env file."
        )

    client = Groq(api_key=api_key)
    completion = client.chat.completions.create(
        model=model,
        max_tokens=max_tokens,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    return completion.choices[0].message.content
