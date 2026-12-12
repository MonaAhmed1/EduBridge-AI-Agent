import pytest

from services.quiz_generator import validate_generated_quiz


def valid_question():
    return {
        "question": "What do plants use for photosynthesis?",
        "options": ["Sunlight", "Moonlight", "Plastic", "Sound"],
        "correct_answer": 0,
        "explanation": "Plants use light energy for photosynthesis.",
        "topic": "Photosynthesis",
    }


def test_quiz_validation_accepts_four_distinct_options_and_answer_index():
    quiz = validate_generated_quiz({"questions": [valid_question()]}, 1)

    assert quiz[0]["correct_answer"] == 0
    assert len(quiz[0]["options"]) == 4
    assert quiz[0]["topic"] == "Photosynthesis"


@pytest.mark.parametrize(
    "mutate",
    [
        lambda item: item.update(options=["same", "same", "third", "fourth"]),
        lambda item: item.update(options=["one", "two", "three"]),
        lambda item: item.update(correct_answer=True),
        lambda item: item.update(correct_answer=4),
        lambda item: item.update(explanation=""),
        lambda item: item.update(topic=""),
    ],
)
def test_quiz_validation_rejects_invalid_question_data(mutate):
    item = valid_question()
    mutate(item)

    with pytest.raises(ValueError):
        validate_generated_quiz({"questions": [item]}, 1)


def test_quiz_validation_requires_exact_question_count_and_response_shape():
    with pytest.raises(ValueError, match="exactly 2"):
        validate_generated_quiz({"questions": [valid_question()]}, 2)
    with pytest.raises(ValueError, match="only a questions"):
        validate_generated_quiz({"questions": [valid_question()], "extra": "field"}, 1)
