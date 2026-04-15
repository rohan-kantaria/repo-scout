import os
import pytest
from unittest.mock import MagicMock, patch


def test_chat_returns_string_response():
    mock_message = MagicMock()
    mock_message.content = "This is an AI response."
    mock_choice = MagicMock()
    mock_choice.message = mock_message
    mock_completion = MagicMock()
    mock_completion.choices = [mock_choice]

    with patch("src.groq_client.Groq") as mock_groq_cls:
        mock_groq_cls.return_value.chat.completions.create.return_value = mock_completion
        with patch.dict(os.environ, {"GROQ_API_KEY": "gsk_test"}):
            from src.groq_client import chat
            result = chat(system="You are helpful.", user="Say hello.")

    assert result == "This is an AI response."


def test_chat_raises_when_api_key_missing():
    with patch.dict(os.environ, {}, clear=True):
        # Remove GROQ_API_KEY if present
        os.environ.pop("GROQ_API_KEY", None)
        # Re-import to pick up env state
        import importlib
        import src.groq_client
        importlib.reload(src.groq_client)
        from src.groq_client import chat
        with pytest.raises(EnvironmentError, match="GROQ_API_KEY"):
            chat(system="test", user="test")
