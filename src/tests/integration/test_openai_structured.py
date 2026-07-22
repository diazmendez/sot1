import os

import pytest
from pydantic import BaseModel

from src.llm.openai_client import call_openai_structured


pytestmark = pytest.mark.integration


class SmokeResponse(BaseModel):
    message: str
    number: int


@pytest.fixture(autouse=True)
def _require_api_key():
    if not os.environ.get("OPENAI_API_KEY"):
        pytest.skip("OPENAI_API_KEY not set")


def _call_structured(model: str) -> SmokeResponse:
    messages = [
        {"role": "system", "content": "Return exactly what is asked in the required schema."},
        {"role": "user", "content": 'Return message="ok" and number=42.'},
    ]
    return call_openai_structured(
        model=model,
        messages=messages,
        response_schema=SmokeResponse,
        temperature=0.0,
        top_p=1.0,
    )


def test_gpt_4_1_mini_structured_output():
    result = _call_structured("gpt-4.1-mini")
    assert isinstance(result, SmokeResponse)
    assert result.message == "ok"
    assert result.number == 42


def test_gpt_4o_mini_structured_output():
    result = _call_structured("gpt-4o-mini")
    assert isinstance(result, SmokeResponse)
    assert result.message == "ok"
    assert result.number == 42
