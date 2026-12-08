from model_bakery import baker

from apps.rubrics.models.rubric import Choice, Question, Rubric


def make_test_rubric(name: str = "Test Rubric") -> Rubric:
    rubric = baker.make(Rubric, name=name)
    default_weight = float(f"{1 / len(Question.CHOICE_TYPES):.3f}")
    for idx, question_type in enumerate(Question.available_types(), start=1):
        question_is_choice_type = question_type in Question.CHOICE_TYPES
        weight = 0.0
        if question_is_choice_type:
            weight = default_weight
        question = baker.make(
            Question,
            id=idx,
            rubric=rubric,
            short_description=f"Question {question_type}",
            long_description=f"This is for question {question_type}",
            help_text=f"This is help text for question {question_type}",
            weight=weight,
            question_type=question_type,
            required=True,
        )
        if question_is_choice_type:
            for key in range(1, 4):
                baker.make(
                    Choice,
                    question=question,
                    order=key,
                    key=str(key),
                    description=f"Choice {key}",
                )
    return rubric
