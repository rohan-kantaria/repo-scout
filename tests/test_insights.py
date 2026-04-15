from unittest.mock import patch
from src.insights import generate_insights

SAMPLE_METADATA = {
    "full_name": "psf/requests",
    "description": "Python HTTP for Humans.",
    "stars": 50000,
    "forks": 9000,
    "open_issues": 200,
    "pushed_at": "2024-01-15 12:00:00",
    "html_url": "https://github.com/psf/requests",
}

SAMPLE_README = "# Requests\nRequests is a simple, yet elegant, HTTP library."


def test_generate_insights_returns_list_of_strings():
    fake_response = "- Well-maintained project\n- Widely adopted\n- Beginner-friendly"
    with patch("src.insights.chat", return_value=fake_response):
        result = generate_insights(SAMPLE_METADATA, SAMPLE_README)
    assert isinstance(result, list)
    assert all(isinstance(item, str) for item in result)
    assert len(result) >= 1


def test_generate_insights_handles_empty_readme():
    fake_response = "- Active community\n- Good documentation"
    with patch("src.insights.chat", return_value=fake_response):
        result = generate_insights(SAMPLE_METADATA, None)
    assert isinstance(result, list)


def test_generate_insights_parses_bullet_lines():
    fake_response = "- First insight\n- Second insight\n- Third insight"
    with patch("src.insights.chat", return_value=fake_response):
        result = generate_insights(SAMPLE_METADATA, SAMPLE_README)
    assert len(result) == 3
    assert result[0] == "First insight"
