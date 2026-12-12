import pytest

from services.learning_tools import calculate, evaluate_quiz, execute_learning_tool


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        ("(85 + 90 + 95) / 3", 90.0),
        ("2.5 * (4 - 1)", 7.5),
        ("10 / 4", 2.5),
    ],
)
def test_calculate_supports_basic_arithmetic(expression, expected):
    assert calculate(expression) == expected


@pytest.mark.parametrize(
    "expression",
    [
        "",
        "1 / 0",
        "2 ** 10",
        "__import__('os').system('whoami')",
        "float('inf')",
        "1 +",
    ],
)
def test_calculate_rejects_invalid_or_unsafe_expressions(expression):
    with pytest.raises(ValueError):
        calculate(expression)


def test_evaluate_quiz_returns_score_feedback_and_revision_topics():
    result = evaluate_quiz(
        [
            {
                "question": "2 + 2?",
                "correct_answer": "4",
                "topic": "Arithmetic",
            },
            {
                "question": "Capital of France?",
                "correct_answer": "Paris",
                "topic": "Geography",
            },
        ],
        [" 4 ", "London"],
    )

    assert result["total_questions"] == 2
    assert result["correct_answers"] == 1
    assert result["incorrect_answers"] == 1
    assert result["percentage"] == 50.0
    assert [item["is_correct"] for item in result["individual_feedback"]] == [
        True,
        False,
    ]
    assert result["recommended_topics"] == ["Geography"]


@pytest.mark.parametrize(
    ("questions", "answers"),
    [
        ([], []),
        ([{"question": "Q", "correct_answer": "A", "topic": "T"}], []),
        ([{"question": "Q", "correct_answer": "A"}], ["A"]),
        ([{"question": "Q", "correct_answer": "A", "topic": "T"}], [None]),
    ],
)
def test_evaluate_quiz_rejects_invalid_question_or_answer_data(questions, answers):
    with pytest.raises(ValueError):
        evaluate_quiz(questions, answers)


def test_tool_execution_validates_arguments_before_calling_tool():
    assert execute_learning_tool("calculate", {"expression": "2 + 3"}) == {
        "expression": "2 + 3",
        "result": 5.0,
    }

    with pytest.raises(ValueError, match="exactly one string"):
        execute_learning_tool("calculate", {"expression": "1 + 1", "extra": True})
    with pytest.raises(ValueError, match="one answer per question"):
        execute_learning_tool(
            "evaluate_quiz",
            {
                "questions": [
                    {"question": "Q", "correct_answer": "A", "topic": "T"}
                ],
                "user_answers": [],
            },
        )
    with pytest.raises(ValueError, match="Unknown tool"):
        execute_learning_tool("unknown", {})
