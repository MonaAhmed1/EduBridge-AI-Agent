"""Validation helpers for document-grounded, multiple-choice quizzes."""

from typing import Any


DIFFICULTIES = ("Easy", "Medium", "Hard")
MAX_QUIZ_QUESTIONS = 20


def validate_generated_quiz(payload: Any, expected_count: int) -> list[dict[str, Any]]:
    """Validate Gemini's structured quiz response before it reaches the UI."""
    if not isinstance(payload, dict) or set(payload) != {"questions"}:
        raise ValueError("quiz response must contain only a questions array.")
    questions = payload["questions"]
    if not isinstance(questions, list) or len(questions) != expected_count:
        raise ValueError(f"quiz must contain exactly {expected_count} questions.")

    validated = []
    for index, item in enumerate(questions, start=1):
        if not isinstance(item, dict) or set(item) != {
            "question",
            "options",
            "correct_answer",
            "explanation",
            "topic",
        }:
            raise ValueError(f"question {index} has an invalid shape.")
        question = item["question"]
        options = item["options"]
        correct_answer = item["correct_answer"]
        explanation = item["explanation"]
        topic = item["topic"]
        if not isinstance(question, str) or not question.strip():
            raise ValueError(f"question {index} needs non-empty question text.")
        if (
            not isinstance(options, list)
            or len(options) != 4
            or any(not isinstance(option, str) or not option.strip() for option in options)
            or len({option.strip().casefold() for option in options}) != 4
        ):
            raise ValueError(f"question {index} must have four distinct, non-empty options.")
        if type(correct_answer) is not int or not 0 <= correct_answer < 4:
            raise ValueError(f"question {index} must identify a correct option from 0 to 3.")
        if not isinstance(explanation, str) or not explanation.strip():
            raise ValueError(f"question {index} needs a non-empty explanation.")
        if not isinstance(topic, str) or not topic.strip():
            raise ValueError(f"question {index} needs a non-empty topic.")
        validated.append(
            {
                "question": question.strip(),
                "options": [option.strip() for option in options],
                "correct_answer": correct_answer,
                "explanation": explanation.strip(),
                "topic": topic.strip(),
            }
        )
    return validated
