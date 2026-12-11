"""Learning flow contracts: sequencing, persistence, context isolation and real speaking evidence."""
from sqlalchemy import select

from app.domain.content.story_course import COURSE_ID, COURSES
from app.models import LearningEnrollment, LearningPracticeEntry, LearningProgress, MissionAttempt
from tests.helpers import signup
from tests.test_course_and_practice import _attempt

BASE = f"/v1/learning/courses/{COURSE_ID}"


def submit(client, headers, lesson, answers=None, context="networking", action="complete"):
    return client.post(f"{BASE}/lessons/{lesson}/{action}", headers=headers,
                       json={"context": context, "answers": answers or {}})


def test_catalog_discovery_and_backward_compatibility(client):
    headers = signup(client)
    catalog = client.get("/v1/learning/courses", headers=headers).json()
    assert len(catalog["courses"]) == 1
    assert catalog["courses"][0]["id"] == COURSE_ID
    assert catalog["courses"][0]["total_lessons"] == 24
    legacy = client.get("/v1/course", headers=headers).json()
    assert len(legacy["modules"]) == 4 and legacy["track"]["id"] == "business"
    detail = client.get(BASE, headers=headers).json()
    assert detail["next_lesson_id"] == "find.notice"
    assert detail["units"][0]["lessons"][1]["status"] == "available"
    assert "answer" not in detail["units"][0]["lessons"][0]
    assert "explanation" not in detail["units"][0]["lessons"][0]
    client.post("/v1/course/track", headers=headers, json={"track": "interviews"})
    recommended = client.get("/v1/learning/courses", headers=headers).json()["courses"][0]
    assert recommended["recommended"] and recommended["selected_context"] == "interviews"
    assert client.get(BASE).status_code == 401
    assert client.get("/v1/learning/courses/missing", headers=headers).status_code == 404


def test_checks_drafts_and_contexts_are_persistent_and_isolated(client):
    headers = signup(client)
    other = signup(client)
    # Exploration is available immediately; recommendations never become gates.
    assert submit(client, other, "shape.notice", {"choice": "1"}).status_code == 200
    wrong = submit(client, headers, "find.notice", {"choice": "0"}).json()
    assert not wrong["accepted"] and wrong["course"]["completed_lessons"] == 0
    right = submit(client, headers, "find.notice", {"choice": "1"}).json()
    assert right["accepted"] and right["course"]["completed_lessons"] == 1
    answers = {"moment": "I fixed a bike", "meaning": "I like figuring out problems", "opening": "I learned to repair bikes"}
    saved = submit(client, headers, "find.build", answers, action="draft").json()
    assert saved["course"]["completed_lessons"] == 1
    assert saved["course"]["units"][0]["lessons"][2]["saved_answers"] == answers
    assert submit(client, headers, "find.build", {"moment": "x"}).status_code == 422
    assert submit(client, headers, "find.build", {"moment": "x" * 2001}).status_code == 422
    assert submit(client, headers, "find.build", {"secret": "not a field"}).status_code == 422
    assert submit(client, headers, "find.build", answers).json()["course"]["completed_lessons"] == 2
    switched = client.post(f"{BASE}/context", headers=headers, json={"context": "interviews"}).json()
    assert switched["completed_lessons"] == 0
    assert client.get(BASE, headers=headers).json()["selected_context"] == "interviews"
    restored = client.post(f"{BASE}/context", headers=headers, json={"context": "networking"}).json()
    assert restored["completed_lessons"] == 2
    assert restored["units"][0]["lessons"][2]["saved_answers"] == answers
    exported = client.get("/v1/me/export", headers=headers).json()
    assert exported["learning"]["courses"][0]["context"] == "networking"
    assert any(row["answers"] == answers for row in exported["learning"]["lessons"])
    assert client.get(BASE, headers=other).json()["completed_lessons"] == 1
    assert client.get(BASE, headers=other).json()["units"][0]["lessons"][2]["saved_answers"] == {}
    assert client.post(f"{BASE}/context", headers=headers, json={"context": "invalid"}).status_code == 422
    assert submit(client, headers, "missing").status_code == 404
    assert client.get("/v1/course", headers=headers).json()["track"]["id"] == "business"
    assert client.post("/v1/course/focus", headers=headers,
                       json={"module_id": f"{COURSE_ID}.networking.find"}).status_code == 404


def test_all_24_steps_speaking_feedback_and_retry_idempotence(client, audio_dir):
    headers = signup(client)
    client.post("/v1/billing/dev-grant", headers=headers, json={"tier": "pro"})
    before_profile = client.get("/v1/profile", headers=headers).json()
    count = 0
    for unit in COURSES[COURSE_ID]["units"]:
        for lesson in unit["lessons"]:
            answers = {f["id"]: f"A useful specific response for {f['id']}." for f in lesson["fields"]}
            if lesson["kind"] == "check":
                answers = {"choice": lesson["answer"]}
            if lesson["kind"] == "speak":
                assert submit(client, headers, lesson["id"]).status_code == 409
                mission_id = f"{COURSE_ID}.networking.{unit['id']}.practice"
                attempt_id = _attempt(client, headers, audio_dir, mission_id, [
                    "Our club kept missing deadlines. When the venue canceled I split the work into jobs. "
                    "We found owners for each job and ran the event. Now we agree on owners first.",
                    "Because I wanted everyone to have a clear next step. What has worked for your team?",
                ])
                # Unusable audio must not count as practiced, even if a conversation exists.
                with client.app.state.services.session_factory() as db:
                    row = db.get(MissionAttempt, attempt_id)
                    original = row.feedback
                    row.feedback = {**original, "assessable": "no"}
                    db.commit()
                assert submit(client, headers, lesson["id"]).status_code == 409
                with client.app.state.services.session_factory() as db:
                    db.get(MissionAttempt, attempt_id).feedback = original
                    db.commit()
            response = submit(client, headers, lesson["id"], answers)
            assert response.status_code == 200, response.text
            count += 1
            assert response.json()["course"]["completed_lessons"] == count
            assert submit(client, headers, lesson["id"], answers).json()["course"]["completed_lessons"] == count
    complete = client.get(BASE, headers=headers).json()
    assert complete["completed_lessons"] == 24 and complete["next_lesson_id"] is None
    assert all(x["status"] == "completed" for unit in complete["units"] for x in unit["lessons"])
    assert client.get("/v1/profile", headers=headers).json()["dimensions"] == before_profile["dimensions"]
    with client.app.state.services.session_factory() as db:
        assert len(list(db.scalars(select(LearningProgress)))) == 24
    assert client.delete("/v1/me", headers=headers).status_code == 204
    with client.app.state.services.session_factory() as db:
        assert list(db.scalars(select(LearningProgress))) == []
        assert list(db.scalars(select(LearningEnrollment))) == []
        assert list(db.scalars(select(LearningPracticeEntry))) == []


def test_first_course_is_free_without_unlocking_other_paid_missions(client):
    headers = signup(client)
    mission = f"{COURSE_ID}.networking.find.practice"
    detail = client.get(f"/v1/missions/{mission}", headers=headers).json()
    assert detail["status"] == "available"
    started = client.post("/v1/conversations", headers=headers, json={"kind": "mission", "mission_id": mission})
    assert started.status_code == 200, started.text
    # Every practice in both contexts is free, including retries. Legacy Pro gates stay intact.
    for context in ("networking", "interviews"):
        for unit in COURSES[COURSE_ID]["units"]:
            other = f"{COURSE_ID}.{context}.{unit['id']}.practice"
            assert client.post("/v1/conversations", headers=headers,
                               json={"kind": "mission", "mission_id": other}).status_code == 200
    for other in ["business.m2.learn", "negotiation.m2.learn"]:
        assert client.post("/v1/conversations", headers=headers,
                           json={"kind": "mission", "mission_id": other}).status_code == 402
    assert client.post("/v1/conversations", headers=headers,
                       json={"kind": "mission", "mission_id": mission}).status_code == 200


def test_feedback_becomes_practice_and_a_nonblocking_return(client, audio_dir, monkeypatch):
    from datetime import timedelta

    from app.services import learning_practice
    from app.timeutil import iso, utcnow

    headers, other = signup(client), signup(client)
    mission_id = f"{COURSE_ID}.networking.shape.practice"
    attempt_id = _attempt(client, headers, audio_dir, mission_id, [
        "Our club missed deadlines. When our venue canceled I gave each task an owner. We saved the event.",
        "The change was assigning an owner. What helped your team?",
    ])
    with client.app.state.services.session_factory() as db:
        row = db.get(MissionAttempt, attempt_id)
        row.feedback = {**row.feedback, "one_change": "Explain why assigning owners changed the outcome."}
        db.commit()
    url = f"{BASE}/practice/shape"
    query = {"context": "networking", "attempt_id": attempt_id}
    result = client.get(url, headers=headers, params=query)
    assert result.status_code == 200, result.text
    practice = result.json()
    assert practice["focus"] == "Explain why assigning owners changed the outcome."
    assert practice["source_attempt_id"] == attempt_id
    assert practice["due_at"] is None and not practice["is_due"]
    assert client.get(url, headers=other, params=query).status_code == 404
    assert client.get(url, headers=headers, params={**query, "context": "interviews"}).status_code == 404
    before = client.get("/v1/profile", headers=headers).json()["dimensions"]
    now = utcnow()
    monkeypatch.setattr(learning_practice, "utcnow", lambda: now)
    body = {"context": "networking", "request_id": "real-conversation-001", "source_attempt_id": attempt_id,
            "answers": {"tried": "I explained the connection to a classmate.",
                        "noticed": "They could explain why ownership changed the outcome."}}
    saved = client.post(url, headers=headers, json=body).json()
    assert saved["completed_conversations"] == 1
    assert saved["due_at"] == iso(now + timedelta(days=3)) and not saved["is_due"]
    assert saved["previous_reflection"]["focus"] == practice["focus"]
    assert client.post(url, headers=headers, json=body).json()["completed_conversations"] == 1
    assert client.post(url, headers=headers, json={**body, "answers": {**body["answers"], "noticed": "A different reflection."}}).status_code == 409
    detail = client.get(BASE, headers=headers).json()
    assert detail["completed_lessons"] == 1  # The real-life lesson, not all of the unit.
    assert all(step["status"] != "locked" for unit in detail["units"] for step in unit["lessons"])
    assert len(detail["return_practice"]) == 1
    assert client.get(url, headers=headers, params={"context": "interviews"}).json()["completed_conversations"] == 0
    assert client.get(url, headers=other, params={"context": "networking"}).json()["completed_conversations"] == 0
    later = now + timedelta(days=4)
    monkeypatch.setattr(learning_practice, "utcnow", lambda: later)
    assert client.get(url, headers=headers, params=query).json()["is_due"]
    returned = client.post(url, headers=headers, json={**body, "request_id": "real-conversation-002"}).json()
    assert returned["completed_conversations"] == 2
    assert returned["due_at"] == iso(later + timedelta(days=3)) and not returned["is_due"]
    assert client.get("/v1/profile", headers=headers).json()["dimensions"] == before
    assert len(client.get("/v1/me/export", headers=headers).json()["learning_practice"]) == 2
    with client.app.state.services.session_factory() as db:
        row = db.get(MissionAttempt, attempt_id)
        row.feedback = {**row.feedback, "assessable": "no"}
        db.commit()
    assert client.get(url, headers=headers, params=query).status_code == 409
    assert client.post(url, headers=headers, json={**body, "request_id": "real-conversation-003"}).status_code == 409
    assert client.delete("/v1/me", headers=headers).status_code == 204
    with client.app.state.services.session_factory() as db:
        assert list(db.scalars(select(LearningPracticeEntry))) == []
