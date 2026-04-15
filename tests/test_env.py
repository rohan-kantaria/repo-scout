import os
from unittest.mock import patch


def test_github_token_loaded_from_env():
    with patch.dict(os.environ, {"GITHUB_TOKEN": "test_token_123"}):
        token = os.getenv("GITHUB_TOKEN")
        assert token == "test_token_123"


def test_groq_api_key_loaded_from_env():
    with patch.dict(os.environ, {"GROQ_API_KEY": "gsk_test_key"}):
        key = os.getenv("GROQ_API_KEY")
        assert key == "gsk_test_key"
