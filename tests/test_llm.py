import json
import os
from unittest.mock import patch

from jobagent.llm import complete


def test_fake_provider_score():
    with patch.dict(os.environ, {"LLM_PROVIDER": "fake"}):
        result = complete("Score this job for a fresher")
        data = json.loads(result)
        assert "score" in data
        assert "reason" in data


def test_fake_provider_authenticity():
    with patch.dict(os.environ, {"LLM_PROVIDER": "fake"}):
        result = complete("Check authenticity of this company")
        data = json.loads(result)
        assert "authenticity_score" in data
        assert "red_flags" in data


def test_fake_provider_generic():
    with patch.dict(os.environ, {"LLM_PROVIDER": "fake"}):
        result = complete("Hello world")
        assert isinstance(result, str)
        assert len(result) > 0


def test_openai_provider_mocked():
    mock_response = {
        "choices": [{"message": {"content": "mocked response"}}]
    }
    with patch.dict(os.environ, {"LLM_PROVIDER": "openai", "LLM_API_KEY": "fake-key"}):
        with patch("jobagent.llm.requests.post") as mock_post:
            mock_post.return_value.json.return_value = mock_response
            mock_post.return_value.raise_for_status = lambda: None
            result = complete("Test prompt")
            assert result == "mocked response"
            mock_post.assert_called_once()
