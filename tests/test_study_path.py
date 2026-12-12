import pytest

from services.study_path import validate_study_path


def valid_steps():
    return [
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
            "references": [1, 2],
        },
        {
            "concept": "Glucose",
            "category": "related",
            "learning_order": 3,
            "explanation": "The process stores energy in glucose.",
            "references": [2],
        },
    ]


def test_study_path_validation_keeps_order_and_references():
    steps = validate_study_path({"steps": valid_steps()}, reference_count=2)

    assert [step["learning_order"] for step in steps] == [1, 2, 3]
    assert steps[1]["references"] == [1, 2]
    assert {step["category"] for step in steps} == {"main", "related"}


@pytest.mark.parametrize(
    "mutate",
    [
        lambda steps: steps[0].update(category=["main"]),
        lambda steps: steps[1].update(learning_order=1),
        lambda steps: steps[2].update(references=[3]),
        lambda steps: steps[2].update(references=[]),
        lambda steps: steps[1].update(concept="light energy"),
        lambda steps: steps[2].update(explanation=""),
    ],
)
def test_study_path_validation_rejects_bad_order_or_unreferenced_concepts(mutate):
    steps = valid_steps()
    mutate(steps)

    with pytest.raises(ValueError):
        validate_study_path({"steps": steps}, reference_count=2)


def test_study_path_requires_main_and_related_concepts_and_three_steps():
    steps = valid_steps()[:2]
    with pytest.raises(ValueError, match="between 3 and 8"):
        validate_study_path({"steps": steps}, reference_count=2)

    steps = valid_steps()
    steps[-1]["category"] = "main"
    with pytest.raises(ValueError, match="main and related"):
        validate_study_path({"steps": steps}, reference_count=2)
