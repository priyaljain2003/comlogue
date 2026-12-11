"""Catalog discovery, context-specific drafts and evidence-checked lesson completion."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..domain.content.story_course import COURSES
from ..domain.course import MISSIONS
from ..errors import conflict, not_found, validation
from ..learning_schemas import (
    LearningCatalog,
    LearningCourse,
    LearningCourseSummary,
    LearningResult,
    LearningSubmission,
)
from ..models import LearningEnrollment, LearningProgress, MissionAttempt, User
from ..timeutil import utcnow
from . import course as course_service
from . import learning_practice, progress, users


def definition(course_id):
    if course_id not in COURSES:
        raise not_found("Course")
    return COURSES[course_id]


def enrollment(db, user, course_id):
    return db.scalar(select(LearningEnrollment).where(LearningEnrollment.user_id == user.id,
                                                     LearningEnrollment.course_id == course_id))


def context_for(db, user, course, context=None):
    if context is None:
        row = enrollment(db, user, course["id"])
        suggested = "interviews" if users.goal_track(user) == "interviews" and "interviews" in course["contexts"] else next(iter(course["contexts"]))
        context = row.context if row else suggested
    if context not in course["contexts"]:
        raise validation("Choose one of this course's practice options.")
    return context


def rows_for(db, user, course_id, context):
    return {x.lesson_id: x for x in db.scalars(select(LearningProgress).where(
        LearningProgress.user_id == user.id, LearningProgress.course_id == course_id, LearningProgress.context == context))}


def detail(db: Session, user: User, course_id: str, context: str | None = None) -> LearningCourse:
    course = definition(course_id)
    context = context_for(db, user, course, context)
    rows = rows_for(db, user, course_id, context)
    units, next_id, completed, total = [], None, 0, 0
    free_id = course_service.build_course_free_id(db, user)
    for unit in course["units"]:
        lessons = []
        for lesson in unit["lessons"]:
            total += 1
            row = rows.get(lesson["id"])
            done = row is not None and row.completed_at is not None
            completed += int(done)
            if not done and next_id is None:
                next_id = lesson["id"]
            mission_id = f"{course_id}.{context}.{unit['id']}.practice" if lesson["kind"] == "speak" else None
            locked = False
            if mission_id:
                status, _ = course_service.mission_status(user, MISSIONS[mission_id], {}, free_id, users.is_pro(user))
                locked = status == "locked"
            lessons.append({**{k: v for k, v in lesson.items() if k not in ("answer", "explanation", "feedback")},
                            "status": "completed" if done else "available",
                            "saved_answers": row.answers if row else {}, "mission_id": mission_id,
                            "practice_locked": locked})
        units.append({**{k: v for k, v in unit.items() if k != "lessons"}, "lessons": lessons})
    recommended = users.goal_track(user) in course["related_tracks"]
    return LearningCourse(
        id=course_id, title=course["title"], subtitle=course["subtitle"], symbol=course["symbol"],
        contexts=[{"id": k, "title": v} for k, v in course["contexts"].items()], selected_context=context,
        recommended=recommended,
        recommendation=("Recommended for your goal" if recommended else "For networking and interview prep")
        + (" · Free" if course["practice_access"] == "free" else ""),
        completed_lessons=completed, total_lessons=total, next_lesson_id=next_id,
        description=course["description"], units=units,
        return_practice=[learning_practice.practice(db, user, course_id, u["id"], context)
                         for u in course["units"] if learning_practice.entries(db, user, course_id, u["id"], context)],
        progress_note="Steps completed, not a communication score. Your communication profile changes only with conversation evidence.")


def catalog(db, user):
    courses = [LearningCourseSummary.model_validate(detail(db, user, cid).model_dump()) for cid in COURSES]
    return LearningCatalog(courses=sorted(courses, key=lambda c: not c.recommended))


def select_context(db, user, course_id, context):
    course = definition(course_id)
    context_for(db, user, course, context)
    row = enrollment(db, user, course_id)
    if row is None:
        db.add(LearningEnrollment(user_id=user.id, course_id=course_id, context=context))
    else:
        row.context = context
    db.flush()
    return detail(db, user, course_id, context)


def submit(db, user, course_id, lesson_id, body: LearningSubmission, *, draft=False):
    course = definition(course_id)
    context = context_for(db, user, course, body.context)
    lesson = next((item for unit in course["units"] for item in unit["lessons"] if item["id"] == lesson_id), None)
    if lesson is None:
        raise not_found("Lesson")
    current = detail(db, user, course_id, context)
    visible = next(item for unit in current.units for item in unit.lessons if item.id == lesson_id)
    allowed = {f["id"] for f in lesson["fields"]} | ({"choice"} if lesson["kind"] == "check" else set())
    if body.answers.keys() - allowed:
        raise validation("This response contains a field that is not part of the lesson.")
    if lesson["kind"] == "check" and "choice" in body.answers:
        if body.answers["choice"] not in {c["id"] for c in lesson["choices"]}:
            raise validation("Choose one of the answers shown in this exercise.")
    if not draft:
        if lesson["kind"] == "check" and body.answers.get("choice") != lesson["answer"]:
            feedback = lesson.get("feedback", {}).get(body.answers.get("choice"), lesson["explanation"])
            return LearningResult(accepted=False, message=feedback + " Try another answer.", course=current)
        if lesson["kind"] in ("write", "real_life"):
            for f in lesson["fields"]:
                if len(body.answers.get(f["id"], "")) < 10:
                    raise validation(f"Add a little more detail to '{f['label']}' before continuing.")
        if lesson["kind"] == "speak":
            attempts = db.scalars(select(MissionAttempt).where(
                MissionAttempt.user_id == user.id, MissionAttempt.mission_id == visible.mission_id,
                MissionAttempt.status == "complete"))
            if not any((a.feedback or {}).get("assessable") in ("yes", "partly") for a in attempts):
                raise conflict("Finish a speaking practice with usable audio first. If the audio was unclear, try again.")
    row = rows_for(db, user, course_id, context).get(lesson_id)
    if row is None:
        row = LearningProgress(user_id=user.id, course_id=course_id, context=context, lesson_id=lesson_id)
        db.add(row)
    row.answers = body.answers
    if not draft and row.completed_at is None:
        row.completed_at = utcnow()
        if lesson["kind"] == "real_life":
            db.flush()
            unit_id = next(u["id"] for u in course["units"] if any(item["id"] == lesson_id for item in u["lessons"]))
            learning_practice.record(db, user, course_id, unit_id, context, body.answers,
                                     f"lesson:{course_id}:{context}:{lesson_id}")
        else:
            # Spoken attempts already contribute to practice days; reading and quiz taps do not inflate them.
            progress.log_activity(db, user.id, "lesson_completed", lesson["title"], 0, f"{course_id}.{lesson_id}")
    db.flush()
    updated = select_context(db, user, course_id, context)
    message = "Draft saved. Come back whenever you like." if draft else (
        lesson.get("explanation") or "Step complete. Take this into your next conversation.")
    if not draft and updated.next_lesson_id is None:
        message = "Course complete. Revisit your story in a few days, or try the other practice option with a new listener."
    return LearningResult(accepted=True, message=message, course=updated)
