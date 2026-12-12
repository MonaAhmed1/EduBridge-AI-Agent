"""Validated local tools exposed to Gemini through native function calling."""

import ast
import math
import operator
from typing import Any


_BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}
_UNARY_OPERATORS = {ast.UAdd: operator.pos, ast.USub: operator.neg}


def calculate(expression: str) -> float:
    """Evaluate a basic arithmetic expression without executing Python code."""
    if not isinstance(expression, str) or not expression.strip():
        raise ValueError("expression must be a non-empty string.")
    if len(expression) > 256:
        raise ValueError("expression must be 256 characters or fewer.")

    try:
        parsed = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise ValueError("expression is not valid arithmetic.") from exc

    if sum(1 for _ in ast.walk(parsed)) > 64:
        raise ValueError("expression contains too many operations.")

    def evaluate(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return evaluate(node.body)
        if isinstance(node, ast.Constant) and type(node.value) in {int, float}:
            try:
                value = float(node.value)
            except OverflowError as exc:
                raise ValueError("numbers must be within the supported range.") from exc
            if not math.isfinite(value):
                raise ValueError("numbers must be finite.")
            return value
        if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPERATORS:
            left = evaluate(node.left)
            right = evaluate(node.right)
            if isinstance(node.op, ast.Div) and right == 0:
                raise ValueError("division by zero is not allowed.")
            try:
                result = _BINARY_OPERATORS[type(node.op)](left, right)
            except OverflowError as exc:
                raise ValueError("result is outside the supported numeric range.") from exc
            if not math.isfinite(result):
                raise ValueError("result must be finite.")
            return result
        if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPERATORS:
            return _UNARY_OPERATORS[type(node.op)](evaluate(node.operand))
        raise ValueError("only numbers, parentheses, +, -, *, and / are allowed.")

    return evaluate(parsed)


def evaluate_quiz(
    questions: list[dict[str, Any]], user_answers: list[str]
) -> dict[str, Any]:
    """Grade positional answers against question data supplied to the tool."""
    if not isinstance(questions, list) or not 1 <= len(questions) <= 100:
        raise ValueError("questions must contain between 1 and 100 items.")
    if not isinstance(user_answers, list) or len(user_answers) != len(questions):
        raise ValueError("user_answers must contain one answer per question.")

    feedback = []
    incorrect_topics: set[str] = set()
    correct_count = 0
    for index, (question, answer) in enumerate(zip(questions, user_answers), start=1):
        if not isinstance(question, dict):
            raise ValueError(f"questions[{index - 1}] must be an object.")
        prompt = question.get("question")
        correct_answer = question.get("correct_answer")
        topic = question.get("topic")
        if not all(isinstance(value, str) and value.strip() for value in (
            prompt,
            correct_answer,
            topic,
        )):
            raise ValueError(
                f"questions[{index - 1}] needs non-empty question, "
                "correct_answer, and topic strings."
            )
        if not isinstance(answer, str):
            raise ValueError(f"user_answers[{index - 1}] must be a string.")

        is_correct = answer.strip().casefold() == correct_answer.strip().casefold()
        if is_correct:
            correct_count += 1
        else:
            incorrect_topics.add(topic.strip())
        feedback.append(
            {
                "question": prompt,
                "topic": topic.strip(),
                "user_answer": answer,
                "correct_answer": correct_answer,
                "is_correct": is_correct,
            }
        )

    total = len(questions)
    return {
        "total_questions": total,
        "correct_answers": correct_count,
        "incorrect_answers": total - correct_count,
        "percentage": round(correct_count * 100 / total, 2),
        "individual_feedback": feedback,
        "recommended_topics": sorted(incorrect_topics, key=str.casefold),
    }


def execute_learning_tool(name: str, arguments: Any) -> Any:
    """Validate function-call arguments before dispatching to a local tool."""
    if not isinstance(arguments, dict):
        raise ValueError("Tool arguments must be an object.")

    if name == "calculate":
        if set(arguments) != {"expression"} or not isinstance(
            arguments.get("expression"), str
        ):
            raise ValueError("calculate requires exactly one string: expression.")
        expression = arguments["expression"]
        return {"expression": expression, "result": calculate(expression)}

    if name == "evaluate_quiz":
        if set(arguments) != {"questions", "user_answers"}:
            raise ValueError(
                "evaluate_quiz requires exactly questions and user_answers."
            )
        return evaluate_quiz(arguments["questions"], arguments["user_answers"])

    raise ValueError(f"Unknown tool: {name}")
