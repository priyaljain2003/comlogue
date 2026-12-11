"""Version-one reusable learning catalog contract. Progress is completion, never a skill score."""
from typing import Literal

from pydantic import Field, field_validator

from .schemas import APIModel


class LearningContext(APIModel):
    id: str
    title: str


class LearningField(APIModel):
    id: str
    label: str
    hint: str
    example: str | None = None


class LearningChoice(APIModel):
    id: str
    text: str


class LearningLesson(APIModel):
    id: str
    title: str
    kind: Literal["check", "write", "speak", "real_life"]
    minutes: int
    teaching: str
    question: str | None = None
    choices: list[LearningChoice] = []
    fields: list[LearningField] = []
    example: str | None = None
    mission_id: str | None = None
    practice_locked: bool = False
    status: Literal["available", "completed", "locked"]
    saved_answers: dict[str, str] = {}


class LearningUnit(APIModel):
    id: str
    title: str
    subtitle: str
    dimension: str
    lessons: list[LearningLesson]


class LearningCourseSummary(APIModel):
    id: str
    title: str
    subtitle: str
    symbol: str
    contexts: list[LearningContext]
    selected_context: str
    recommended: bool
    recommendation: str
    completed_lessons: int
    total_lessons: int
    next_lesson_id: str | None


class LearningPractice(APIModel):
    course_id: str
    context: str
    unit_id: str
    title: str
    mission_id: str
    source_attempt_id: str | None
    focus: str
    prompt: str
    completed_conversations: int
    due_at: str | None
    is_due: bool
    previous_reflection: dict[str, str] | None


class LearningCourse(LearningCourseSummary):
    description: str
    progress_note: str
    units: list[LearningUnit]
    return_practice: list[LearningPractice] = []


class LearningCatalog(APIModel):
    courses: list[LearningCourseSummary]


class LearningContextRequest(APIModel):
    context: str = Field(min_length=1, max_length=40)


class LearningSubmission(LearningContextRequest):
    answers: dict[str, str] = Field(default_factory=dict, max_length=8)

    @field_validator("answers")
    @classmethod
    def bounded_answers(cls, value):
        if any(len(k) > 40 or len(v) > 2000 for k, v in value.items()):
            raise ValueError("Keep each response under 2,000 characters.")
        return {k: v.strip() for k, v in value.items()}


class LearningResult(APIModel):
    accepted: bool
    message: str
    course: LearningCourse


class LearningDictation(APIModel):
    text: str
    needs_review: bool = True


class LearningPracticeSubmission(LearningSubmission):
    request_id: str = Field(min_length=8, max_length=100)
    source_attempt_id: str | None = Field(default=None, max_length=40)
