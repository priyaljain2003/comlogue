"""Turn one piece of conversation feedback into practice, reflection and a later return."""
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from ..domain.content.story_course import COURSES
from ..domain.course import MISSIONS, MODULES
from ..errors import conflict, not_found, validation
from ..learning_schemas import LearningPractice
from ..models import LearningPracticeEntry, LearningProgress, MissionAttempt
from ..timeutil import as_utc, iso, utcnow
from . import progress

RETURN_AFTER = timedelta(days=3)  # Pilot default, not a claim about an optimal learning interval.


def unit_for(course_id, unit_id, context):
    course = COURSES.get(course_id)
    if course is None:
        raise not_found("Course")
    if context not in course["contexts"]:
        raise validation("Choose one of this course's practice options.")
    unit = next((u for u in course["units"] if u["id"] == unit_id), None)
    if unit is None:
        raise not_found("Unit")
    return unit


def entries(db, user, course_id, unit_id, context):
    return list(db.scalars(select(LearningPracticeEntry).where(
        LearningPracticeEntry.user_id == user.id, LearningPracticeEntry.course_id == course_id,
        LearningPracticeEntry.unit_id == unit_id, LearningPracticeEntry.context == context
    ).order_by(LearningPracticeEntry.created_at.desc(), LearningPracticeEntry.id.desc())))


def feedback_focus(db, user, mission_id, attempt_id=None):
    if attempt_id:
        attempt = db.get(MissionAttempt, attempt_id)
        if attempt is None or attempt.user_id != user.id or attempt.mission_id != mission_id:
            raise not_found("Practice attempt")
        if attempt.status != "complete" or (attempt.feedback or {}).get("assessable") not in ("yes", "partly"):
            raise conflict("Wait for usable feedback before choosing a practice focus.")
    else:
        candidates = db.scalars(select(MissionAttempt).where(
            MissionAttempt.user_id == user.id, MissionAttempt.mission_id == mission_id,
            MissionAttempt.status == "complete").order_by(MissionAttempt.created_at.desc(), MissionAttempt.id.desc()))
        attempt = next((a for a in candidates if (a.feedback or {}).get("assessable") in ("yes", "partly")), None)
    change = (attempt.feedback or {}).get("one_change") if attempt else None
    return (change or MODULES[MISSIONS[mission_id].module_id].target_behavior), (attempt.id if attempt else None)


def practice(db, user, course_id, unit_id, context, attempt_id=None, now=None):
    unit = unit_for(course_id, unit_id, context)
    mission_id = f"{course_id}.{context}.{unit_id}.practice"
    logs = entries(db, user, course_id, unit_id, context)
    latest = logs[0] if logs else None
    if latest and attempt_id is None:
        focus, source = latest.focus, latest.source_attempt_id
    else:
        focus, source = feedback_focus(db, user, mission_id, attempt_id)
    due = as_utc(latest.created_at) + RETURN_AFTER if latest else None
    real_lesson = next(item for item in unit["lessons"] if item["kind"] == "real_life")
    prompt = unit["return_prompt"] if latest else real_lesson["teaching"]
    return LearningPractice(
        course_id=course_id, context=context, unit_id=unit_id, title=unit["title"],
        mission_id=mission_id, source_attempt_id=source, focus=focus, prompt=prompt,
        completed_conversations=len(logs), due_at=iso(due), is_due=bool(due and due <= (now or utcnow())),
        previous_reflection={**latest.answers, "focus": latest.focus} if latest else None)


def record(db, user, course_id, unit_id, context, answers, request_id, attempt_id=None):
    unit = unit_for(course_id, unit_id, context)
    if set(answers) != {"tried", "noticed"} or any(len(v.strip()) < 10 or len(v) > 2000 for v in answers.values()):
        raise validation("Describe what you tried and what you noticed in a little more detail.")
    mission_id = f"{course_id}.{context}.{unit_id}.practice"
    focus, source = feedback_focus(db, user, mission_id, attempt_id)
    existing = db.scalar(select(LearningPracticeEntry).where(
        LearningPracticeEntry.user_id == user.id, LearningPracticeEntry.request_id == request_id))
    if existing:
        if (existing.course_id, existing.unit_id, existing.context, existing.answers) != (course_id, unit_id, context, answers):
            raise conflict("This saved reflection already exists. Open a new reflection for another conversation.")
        return practice(db, user, course_id, unit_id, context, attempt_id)
    try:
        with db.begin_nested():
            entry = LearningPracticeEntry(user_id=user.id, course_id=course_id, unit_id=unit_id, context=context,
                                          request_id=request_id, source_attempt_id=source, focus=focus, answers=answers, created_at=utcnow())
            db.add(entry)
            db.flush()
            lesson_id = next(item["id"] for item in unit["lessons"] if item["kind"] == "real_life")
            row = db.scalar(select(LearningProgress).where(
                LearningProgress.user_id == user.id, LearningProgress.course_id == course_id,
                LearningProgress.context == context, LearningProgress.lesson_id == lesson_id))
            if row is None:
                row = LearningProgress(user_id=user.id, course_id=course_id, context=context, lesson_id=lesson_id)
                db.add(row)
            if row.completed_at is None:
                row.answers = answers
                row.completed_at = utcnow()
            progress.log_activity(db, user.id, "real_life", unit["title"], 2, f"learning_practice:{entry.id}")
            progress.award(db, user.id, "first_real_life")
            db.flush()
    except IntegrityError:
        # A retried request may race a successful first save. Verify the saved payload before accepting it.
        duplicate = db.scalar(select(LearningPracticeEntry).where(
            LearningPracticeEntry.user_id == user.id, LearningPracticeEntry.request_id == request_id))
        if duplicate is None:
            raise conflict("Another reflection was saved at the same time. Refresh and try again.") from None
        if (duplicate.course_id, duplicate.unit_id, duplicate.context, duplicate.answers) != (course_id, unit_id, context, answers):
            raise conflict("This reflection was already saved with different details.") from None
    return practice(db, user, course_id, unit_id, context, attempt_id)
