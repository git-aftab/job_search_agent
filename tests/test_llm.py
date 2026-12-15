from unittest.mock import MagicMock, patch

from pydantic import BaseModel, Field

from jobagent.llm import complete, complete_structured, reset_llm


class _TestOutput(BaseModel):
    value: int = Field(ge=0)
    text: str


def test_complete_returns_string():
    mock_llm = MagicMock()
    mock_llm.invoke.return_value = MagicMock(content="Hello from mock")
    with patch("jobagent.llm._llm_instance", mock_llm):
        result = complete("Say hello")
        assert result == "Hello from mock"
        mock_llm.invoke.assert_called_once()


def test_complete_structured_returns_model():
    mock_result = _TestOutput(value=42, text="answer")
    mock_llm = MagicMock()
    mock_structured = MagicMock()
    mock_structured.invoke.return_value = mock_result
    mock_llm.with_structured_output.return_value = mock_structured
    with patch("jobagent.llm._llm_instance", mock_llm):
        result = complete_structured("What is the answer?", _TestOutput)
        assert isinstance(result, _TestOutput)
        assert result.value == 42


def test_reset_llm():
    reset_llm()
    from jobagent.llm import _llm_instance
    assert _llm_instance is None
