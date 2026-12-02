"""Quiz engine: grading, the Level 2 unlock rule, and placement results.

Everything here is a pure function (no database, no web framework), which makes
the rules easy to test and easy to explain.
"""

from dataclasses import dataclass

from app.services.lessons.content import Question

# Score needed on a level quiz to unlock the next level.
LEVEL_PASS_PCT = 70.0
# Score needed on an end-of-lesson quiz to mark the lesson as completed.
LESSON_PASS_PCT = 60.0


@dataclass
class QuestionResult:
    index: int
    your_answer: int | None       # None = skipped or "I'm not sure"
    correct_answer: int
    is_correct: bool
    explanation: str
    topic: str


@dataclass
class Grade:
    correct_count: int
    total: int
    score_pct: float
    results: list[QuestionResult]


def grade(questions: list[Question], answers: list[int | None]) -> Grade:
    """Compare the student's answers with the answer key.

    `answers[i]` is the option index chosen for question i, or None.
    """
    if len(answers) != len(questions):
        raise ValueError(f"Expected {len(questions)} answers, got {len(answers)}")

    results = [
        QuestionResult(
            index=index,
            your_answer=answer,
            correct_answer=question.correct,
            is_correct=answer == question.correct,
            explanation=question.explanation,
            topic=question.topic,
        )
        for index, (question, answer) in enumerate(zip(questions, answers))
    ]
    correct_count = sum(result.is_correct for result in results)
    score_pct = round(100 * correct_count / len(questions), 2) if questions else 0.0
    return Grade(correct_count=correct_count, total=len(questions), score_pct=score_pct, results=results)


def passes_level_quiz(score_pct: float) -> bool:
    """The unlock rule: 70% or higher passes. 69.99% does not."""
    return score_pct >= LEVEL_PASS_PCT


def passes_lesson_quiz(score_pct: float) -> bool:
    return score_pct >= LESSON_PASS_PCT


@dataclass
class TopicResult:
    topic: str            # lesson slug
    correct: int
    total: int
    known: bool           # True only if every question on this topic was right


def placement_topics(grade_result: Grade, lesson_order: list[str]) -> list[TopicResult]:
    """Group placement answers by lesson, in lesson order.

    A topic counts as "known" only when ALL of its questions are correct, so one
    lucky guess on a two-question topic is not enough to skip a lesson.
    """
    topics = []
    for slug in lesson_order:
        on_topic = [result for result in grade_result.results if result.topic == slug]
        if not on_topic:
            continue
        correct = sum(result.is_correct for result in on_topic)
        topics.append(TopicResult(topic=slug, correct=correct, total=len(on_topic), known=correct == len(on_topic)))
    return topics


def recommended_start(topics: list[TopicResult], lesson_order: list[str]) -> str | None:
    """The first lesson, in course order, that the student does not already know.

    Returns None when every topic is known (the student can go to the level quiz).
    """
    known = {topic.topic for topic in topics if topic.known}
    for slug in lesson_order:
        if slug not in known:
            return slug
    return None
