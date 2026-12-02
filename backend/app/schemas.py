"""Request and response shapes for the API (Pydantic v2).

Note what is missing on purpose: quiz questions sent to the browser never
include the correct answer. Answers only come back after the student submits.
"""

import re
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

# A deliberately simple email check. (Strict validators reject ".local"
# addresses such as the demo login demo@mintly.local.)
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _clean_email(value: str) -> str:
    value = value.strip().lower()
    if not _EMAIL_RE.match(value) or len(value) > 255:
        raise ValueError("Enter a valid email address")
    return value


# --- Auth ------------------------------------------------------------------

class SignupRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: str
    password: str = Field(min_length=8, max_length=72)  # bcrypt reads at most 72 bytes

    _email = field_validator("email")(_clean_email)

    @field_validator("name")
    @classmethod
    def _name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Enter your name")
        return value

    @field_validator("password")
    @classmethod
    def _password(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password is too long")
        return value


class LoginRequest(BaseModel):
    email: str
    password: str = Field(min_length=1, max_length=200)

    _email = field_validator("email")(_clean_email)


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    is_admin: bool
    placement_done: bool
    current_level: int


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# --- Lessons ---------------------------------------------------------------

class LessonSummary(BaseModel):
    slug: str
    title: str
    order: int
    summary: str
    completed: bool
    minutes: int = 0                 # estimated reading time


class LevelOut(BaseModel):
    level: int
    title: str
    description: str
    built: bool                      # False = "Coming soon"
    unlocked: bool
    planned_topics: list[str] = []
    lessons: list[LessonSummary] = []
    quiz_available: bool = False
    quiz_best_score: float | None = None
    quiz_passed: bool = False


class PublicQuestion(BaseModel):
    index: int
    question: str
    options: list[str]


class SectionOut(BaseModel):
    anchor: str
    title: str
    markdown: str


class LessonDetail(BaseModel):
    slug: str
    title: str
    level: int
    level_title: str
    order: int
    summary: str
    minutes: int
    completed: bool
    key_terms: list[dict]
    sections: list[SectionOut]
    sources: list[dict]
    quiz: list[PublicQuestion]
    quiz_pass_pct: float
    previous_slug: str | None
    next_slug: str | None


# --- Quizzes ---------------------------------------------------------------

class QuizOut(BaseModel):
    title: str
    description: str
    questions: list[PublicQuestion]
    pass_pct: float | None = None


class QuizSubmission(BaseModel):
    # One entry per question, in order. null means skipped / "I'm not sure".
    answers: list[int | None] = Field(max_length=200)


class QuestionResultOut(BaseModel):
    index: int
    your_answer: int | None
    # None when the answer key is being withheld (a failed level quiz attempt).
    correct_answer: int | None
    is_correct: bool
    explanation: str


class LessonQuizResult(BaseModel):
    score_pct: float
    correct_count: int
    total: int
    passed: bool
    pass_pct: float
    lesson_completed: bool
    results: list[QuestionResultOut]


class LevelQuizResult(BaseModel):
    score_pct: float
    correct_count: int
    total: int
    passed: bool
    pass_pct: float
    unlocked_level: int | None        # the next level, when this attempt passed and one exists
    newly_unlocked: bool
    course_completed: bool            # passed the quiz of the final level
    answers_shown: bool               # False on a failed attempt: the key is withheld
    revise: list[LessonSummary]       # lessons behind the questions that were wrong
    results: list[QuestionResultOut]


class PlacementTopic(BaseModel):
    slug: str
    title: str
    correct: int
    total: int
    known: bool


class PlacementResult(BaseModel):
    score_pct: float
    correct_count: int
    total: int
    topics: list[PlacementTopic]
    recommended_slug: str | None
    recommended_title: str | None
    results: list[QuestionResultOut]


class SkipRequest(BaseModel):
    slugs: list[str] = Field(max_length=20)


class AttemptOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    quiz_type: str
    ref_id: str
    score_pct: float
    created_at: datetime


# --- Budget tracker --------------------------------------------------------

MAX_EXPENSE_PAISE = 100_000_000  # ₹10 lakh: a sanity limit for one student expense


class ExpenseIn(BaseModel):
    amount_paise: int = Field(gt=0, le=MAX_EXPENSE_PAISE)
    category: str
    spent_on: date
    note: str = Field(default="", max_length=200)

    @field_validator("note")
    @classmethod
    def _note(cls, value: str) -> str:
        return value.strip()


class ExpenseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    amount_paise: int
    category: str
    spent_on: date
    note: str
    is_sample: bool


class CategoryTotal(BaseModel):
    category: str
    total_paise: int


class SpendingSummary(BaseModel):
    month: str                     # "2026-11"
    total_paise: int
    count: int = 0                 # number of expenses in the month
    by_category: list[CategoryTotal]
    has_sample_data: bool


# --- Tutor -----------------------------------------------------------------

class TutorQuestion(BaseModel):
    question: str = Field(min_length=2, max_length=500)

    @field_validator("question")
    @classmethod
    def _question(cls, value: str) -> str:
        value = " ".join(value.split())
        if len(value) < 2:
            raise ValueError("Type a question")
        return value


class TutorSource(BaseModel):
    lesson_slug: str
    lesson_title: str
    section_anchor: str
    section_title: str
    lesson_path: str
    similarity: float
    references: list[dict]


class TutorAnswer(BaseModel):
    outcome: str                   # answered | not_covered | refused | offline | locked
    answer: str
    label: str | None
    top_similarity: float | None
    sources: list[TutorSource]
    locked_level: int | None = None


class TutorLogOut(BaseModel):
    id: int
    question: str
    outcome: str
    top_similarity: float | None
    lesson_title: str | None
    user_email: str
    created_at: datetime


class TutorLogPage(BaseModel):
    counts: dict[str, int]         # how many questions ended in each outcome
    min_similarity: float
    logs: list[TutorLogOut]


# --- Dashboard -------------------------------------------------------------

class LastQuiz(BaseModel):
    label: str
    score_pct: float
    created_at: datetime


class NextStep(BaseModel):
    kind: str                      # lesson | level_quiz | done
    title: str
    path: str
    reason: str


class WeekDay(BaseModel):
    day: date
    active: bool


class LevelProgress(BaseModel):
    level: int
    title: str
    unlocked: bool
    completed: int
    total: int
    quiz_passed: bool


class DashboardOut(BaseModel):
    name: str
    current_level: int
    level_title: str
    last_quiz: LastQuiz | None
    recent_quizzes: list[LastQuiz]     # newest first, at most 5
    streak_days: int
    active_today: bool
    week: list[WeekDay]                # the last 7 days, oldest first
    lessons_completed: int             # in the current level
    lessons_total: int
    levels: list[LevelProgress]
    next_step: NextStep
    spending: SpendingSummary
    insights: list[str]                # plain-language notes about this month's spending
