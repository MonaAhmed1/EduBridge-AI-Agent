from types import SimpleNamespace

import pytest

from services.gemini_client import (
    GeminiServiceError,
    GeminiTutor,
    MissingAPIKeyError,
    QuotaExceededError,
)
from google.genai import types


class FakeModels:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.calls = []

    def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return self.response


def test_generate_response_uses_context_and_limited_history():
    models = FakeModels(response=SimpleNamespace(text="Plants use sunlight [1]."))
    tutor = GeminiTutor(
        "test-key",
        "gemini-test",
        client=SimpleNamespace(models=models),
    )
    history = [{"role": "user", "content": f"message {index}"} for index in range(10)]

    answer = tutor.generate_response(
        "How do plants make energy?",
        "Ask Documents",
        [{"source": "biology.txt", "page_number": 2, "text": "Plants use sunlight."}],
        history,
    )

    assert answer == "Plants use sunlight [1]."
    assert len(models.calls) == 1
    assert "biology.txt, page 2" in models.calls[0]["contents"]
    assert "message 9" in models.calls[0]["contents"]
    assert "message 3" not in models.calls[0]["contents"]


def test_missing_api_key_is_explicit():
    tutor = GeminiTutor("", "gemini-test")

    with pytest.raises(MissingAPIKeyError):
        tutor.generate_response("Question", "Explain", [])


def test_quota_errors_are_actionable():
    models = FakeModels(error=RuntimeError("429 RESOURCE_EXHAUSTED"))
    tutor = GeminiTutor("test-key", "gemini-test", client=SimpleNamespace(models=models))

    with pytest.raises(QuotaExceededError, match="free-tier rate limit"):
        tutor.generate_response("Question", "Explain", [])


def test_empty_gemini_response_is_not_reported_as_success():
    models = FakeModels(response=SimpleNamespace(text="  "))
    tutor = GeminiTutor("test-key", "gemini-test", client=SimpleNamespace(models=models))

    with pytest.raises(GeminiServiceError, match="empty response"):
        tutor.generate_response("Question", "Explain", [])


class SequenceModels:
    def __init__(self, responses):
        self.responses = responses
        self.calls = []

    def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        return self.responses.pop(0)


def test_gemini_function_calling_executes_tool_and_returns_followup():
    function_call = types.Part.from_function_call(
        name="calculate",
        args={"expression": "(85 + 90 + 95) / 3"},
    )
    call_response = SimpleNamespace(
        function_calls=[
            SimpleNamespace(
                name="calculate",
                args={"expression": "(85 + 90 + 95) / 3"},
            )
        ],
        candidates=[
            SimpleNamespace(
                content=types.Content(role="model", parts=[function_call])
            )
        ],
    )
    final_response = SimpleNamespace(text="The average is 90.", function_calls=None)
    models = SequenceModels([call_response, final_response])
    tutor = GeminiTutor(
        "test-key",
        "gemini-test",
        client=SimpleNamespace(models=models),
    )

    result = tutor.run_tool_calling("Calculate the average of 85, 90, and 95.")

    assert result.answer == "The average is 90."
    assert result.tool_calls == [
        {
            "name": "calculate",
            "result": {
                "expression": "(85 + 90 + 95) / 3",
                "result": 90.0,
            },
        }
    ]
    config = models.calls[0]["config"]
    assert config.tool_config.function_calling_config.mode == "AUTO"
    assert [function.name for function in config.tools[0].function_declarations] == [
        "calculate",
        "evaluate_quiz",
    ]
    assert models.calls[1]["contents"][-1].role == "user"
    assert (
        models.calls[1]["contents"][-1].parts[0].function_response.response["result"]
        == 90.0
    )


def test_gemini_function_calling_enforces_execution_round_limit():
    function_call = types.Part.from_function_call(
        name="calculate",
        args={"expression": "1 + 1"},
    )
    repeating_response = SimpleNamespace(
        function_calls=[
            SimpleNamespace(name="calculate", args={"expression": "1 + 1"})
        ],
        candidates=[
            SimpleNamespace(
                content=types.Content(role="model", parts=[function_call])
            )
        ],
    )
    models = SequenceModels([repeating_response] * 4)
    tutor = GeminiTutor("test-key", "gemini-test", client=SimpleNamespace(models=models))

    with pytest.raises(GeminiServiceError, match="limit of 3"):
        tutor.run_tool_calling("Calculate 1 + 1.")
    assert len(models.calls) == 4


def test_generate_quiz_uses_structured_json_and_validates_response():
    import json

    quiz_json = json.dumps(
        {
            "questions": [
                {
                    "question": "What do plants use for photosynthesis?",
                    "options": ["Sunlight", "Moonlight", "Plastic", "Sound"],
                    "correct_answer": 0,
                    "explanation": "Plants use light energy.",
                    "topic": "Photosynthesis",
                }
            ]
        }
    )
    models = SequenceModels([SimpleNamespace(text=quiz_json)])
    tutor = GeminiTutor("test-key", "gemini-test", client=SimpleNamespace(models=models))

    quiz = tutor.generate_quiz(
        topic="photosynthesis",
        difficulty="Easy",
        question_count=1,
        context=[
            {
                "source": "biology.txt",
                "page_number": 2,
                "text": "Plants use light energy during photosynthesis.",
            }
        ],
    )

    assert quiz[0]["correct_answer"] == 0
    config = models.calls[0]["config"]
    assert config.response_mime_type == "application/json"
    assert "biology.txt, page 2" in models.calls[0]["contents"]
    assert config.response_schema["properties"]["questions"]["type"] == "array"
    assert "additionalProperties" not in config.response_schema
    assert (
        "additionalProperties"
        not in config.response_schema["properties"]["questions"]["items"]
    )


def test_generate_study_path_uses_structured_output_and_cited_excerpts():
    import json

    payload = {
        "steps": [
            {
                "concept": "Light energy",
                "category": "main",
                "learning_order": 1,
                "explanation": "Plants capture light to begin the process.",
                "references": [1],
            },
            {
                "concept": "Chlorophyll",
                "category": "main",
                "learning_order": 2,
                "explanation": "Chlorophyll absorbs light in plant cells.",
                "references": [1],
            },
            {
                "concept": "Glucose",
                "category": "related",
                "learning_order": 3,
                "explanation": "The process stores energy in glucose.",
                "references": [1],
            },
        ]
    }
    models = SequenceModels([SimpleNamespace(text=json.dumps(payload))])
    tutor = GeminiTutor("test-key", "gemini-test", client=SimpleNamespace(models=models))

    path = tutor.generate_study_path(
        "photosynthesis",
        [
            {
                "source": "biology.pdf",
                "page_number": 3,
                "text": "Plants capture light energy and store it as glucose.",
            }
        ],
    )

    assert len(path) == 3
    assert path[0]["references"] == [1]
    assert "biology.pdf, page 3" in models.calls[0]["contents"]
    config = models.calls[0]["config"]
    assert config.response_mime_type == "application/json"
    assert "additionalProperties" not in config.response_schema
    assert (
        "additionalProperties"
        not in config.response_schema["properties"]["steps"]["items"]
    )


@pytest.mark.parametrize(
    "operation",
    [
        lambda tutor: tutor.run_tool_calling("Calculate 2 + 2."),
        lambda tutor: tutor.generate_quiz("topic", "Easy", 1, []),
        lambda tutor: tutor.generate_study_path("topic", []),
    ],
)
def test_live_gemini_features_require_api_key(operation):
    tutor = GeminiTutor("", "gemini-test")

    with pytest.raises(MissingAPIKeyError):
        operation(tutor)


def test_quiz_and_study_path_reject_missing_context_before_api_call():
    tutor = GeminiTutor(
        "test-key",
        "gemini-test",
        client=SimpleNamespace(models=SequenceModels([])),
    )

    with pytest.raises(ValueError, match="document content"):
        tutor.generate_quiz("topic", "Easy", 1, [])
    with pytest.raises(ValueError, match="document content"):
        tutor.generate_study_path("topic", [])
