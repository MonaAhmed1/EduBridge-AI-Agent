"""Validation for document-grounded study paths."""

from typing import Any


MIN_STUDY_STEPS = 3
MAX_STUDY_STEPS = 8


def validate_study_path(payload: Any, reference_count: int) -> list[dict[str, Any]]:
    """Validate path order, concept types, explanations, and source references."""
    if not isinstance(payload, dict) or set(payload) != {"steps"}:
        raise ValueError("study path response must contain only a steps array.")
    steps = payload["steps"]
    if not isinstance(steps, list) or not MIN_STUDY_STEPS <= len(steps) <= MAX_STUDY_STEPS:
        raise ValueError(
            f"study path must contain between {MIN_STUDY_STEPS} and "
            f"{MAX_STUDY_STEPS} steps."
        )

    validated = []
    concepts: set[str] = set()
    categories: set[str] = set()
    for position, step in enumerate(steps, start=1):
        if not isinstance(step, dict) or set(step) != {
            "concept",
            "category",
            "learning_order",
            "explanation",
            "references",
        }:
            raise ValueError(f"study step {position} has an invalid shape.")
        concept = step["concept"]
        category = step["category"]
        learning_order = step["learning_order"]
        explanation = step["explanation"]
        references = step["references"]
        if not isinstance(concept, str) or not concept.strip():
            raise ValueError(f"study step {position} needs a concept.")
        if not isinstance(category, str) or category not in {"main", "related"}:
            raise ValueError(f"study step {position} category must be main or related.")
        if type(learning_order) is not int or learning_order != position:
            raise ValueError("study step order must be a contiguous sequence starting at 1.")
        if not isinstance(explanation, str) or not explanation.strip():
            raise ValueError(f"study step {position} needs a short explanation.")
        if (
            not isinstance(references, list)
            or not references
            or any(
                type(reference) is not int
                or not 1 <= reference <= reference_count
                for reference in references
            )
        ):
            raise ValueError(
                f"study step {position} must reference retrieved excerpts."
            )
        normalized_concept = concept.strip().casefold()
        if normalized_concept in concepts:
            raise ValueError("study path concepts must be unique.")
        concepts.add(normalized_concept)
        categories.add(category)
        validated.append(
            {
                "concept": concept.strip(),
                "category": category,
                "learning_order": learning_order,
                "explanation": explanation.strip(),
                "references": references,
            }
        )

    if categories != {"main", "related"}:
        raise ValueError("study path must include main and related concepts.")
    return validated
