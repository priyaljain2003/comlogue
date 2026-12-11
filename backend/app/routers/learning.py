"""The learning catalog has its own progress, separate from assessments and goal tracks."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..deps import current_user, get_db
from ..learning_schemas import (
    LearningCatalog,
    LearningContextRequest,
    LearningCourse,
    LearningPractice,
    LearningPracticeSubmission,
    LearningResult,
    LearningSubmission,
)
from ..models import User
from ..services import learning, learning_practice

router = APIRouter(prefix="/v1/learning/courses", tags=["learning"])


@router.get("", response_model=LearningCatalog)
def catalog(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return learning.catalog(db, user)


@router.get("/{course_id}", response_model=LearningCourse)
def detail(course_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)):
    return learning.detail(db, user, course_id)


@router.post("/{course_id}/context", response_model=LearningCourse)
def context(course_id: str, body: LearningContextRequest, db: Session = Depends(get_db), user: User = Depends(current_user)):
    return learning.select_context(db, user, course_id, body.context)


@router.post("/{course_id}/lessons/{lesson_id}/complete", response_model=LearningResult)
def complete(course_id: str, lesson_id: str, body: LearningSubmission,
             db: Session = Depends(get_db), user: User = Depends(current_user)):
    return learning.submit(db, user, course_id, lesson_id, body)


@router.post("/{course_id}/lessons/{lesson_id}/draft", response_model=LearningResult)
def draft(course_id: str, lesson_id: str, body: LearningSubmission,
          db: Session = Depends(get_db), user: User = Depends(current_user)):
    return learning.submit(db, user, course_id, lesson_id, body, draft=True)


@router.get("/{course_id}/practice/{unit_id}", response_model=LearningPractice)
def practice(course_id: str, unit_id: str, context: str, attempt_id: str | None = None,
             db: Session = Depends(get_db), user: User = Depends(current_user)):
    return learning_practice.practice(db, user, course_id, unit_id, context, attempt_id)


@router.post("/{course_id}/practice/{unit_id}", response_model=LearningPractice)
def record_practice(course_id: str, unit_id: str, body: LearningPracticeSubmission,
                    db: Session = Depends(get_db), user: User = Depends(current_user)):
    return learning_practice.record(db, user, course_id, unit_id, body.context, body.answers,
                                    body.request_id, body.source_attempt_id)
