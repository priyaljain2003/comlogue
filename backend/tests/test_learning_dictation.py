"""Dictation is editable draft text, not an assessment, saved lesson or synthetic demo answer."""
from pathlib import Path

import numpy as np
import pytest

from app.ai.types import TranscriptionResult
from app.audio.ffmpeg import wav_bytes
from app.errors import AIUnavailableError
from app.routers import learning as router
from tests.helpers import signup, speech_file
from tests.test_learning import BASE, submit


def test_choice_feedback_is_specific_without_leaking_answers(client):
    headers = signup(client)
    lesson = client.get(BASE, headers=headers).json()["units"][0]["lessons"][1]
    assert lesson["id"] == "find.repair" and lesson["example"]
    assert not {"answer", "explanation", "feedback"}.intersection(lesson)
    responses = [submit(client, headers, "find.repair", {"choice": str(i)}).json() for i in range(3)]
    assert len({r["message"] for r in responses}) == 3
    assert [r["accepted"] for r in responses] == [False, False, True]
    assert responses[0]["course"]["completed_lessons"] == 0
    assert submit(client, headers, "find.repair", {"choice": "999"}).status_code == 422
    assert submit(client, headers, "find.repair", {"choice": "999"}, action="draft").status_code == 422


def post_audio(client, headers, audio, **fields):
    return client.post(f"{BASE}/lessons/find.build/dictation", headers=headers,
                       data={"context": "networking", "field_id": "opening", **fields},
                       files={"audio": ("answer.wav", audio, "audio/wav")})


def capture_uploads(monkeypatch):
    paths = []
    original = router.save_upload

    def save(*args):
        saved = original(*args)
        paths.append(saved.path)
        return saved
    monkeypatch.setattr(router, "save_upload", save)
    return paths


def test_dictation_auth_consent_and_demo_are_explicit(client):
    headers = signup(client)
    assert post_audio(client, {}, b"audio").status_code == 401
    assert post_audio(client, signup(client, consent=False), b"audio").status_code == 403
    assert post_audio(client, headers, b"audio", field_id="choice").status_code == 422
    assert post_audio(client, headers, b"audio", context="unknown").status_code == 422
    response = post_audio(client, headers, b"audio")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "dictation_unavailable"
    assert post_audio(client, headers, b"x" * (10 * 1024 * 1024 + 1)).status_code == 413


def test_dictation_returns_only_draft_and_cleans_audio(client, audio_dir, monkeypatch):
    headers = signup(client)
    svc = client.app.state.services
    monkeypatch.setattr(svc.ai, "demo", False)
    paths = capture_uploads(monkeypatch)
    provider_paths = []

    def transcribe(path, **kwargs):
        provider_paths.extend([path, kwargs["hint"].wav_path])
        assert Path(path).is_file()
        return TranscriptionResult(text="I learned to repair bikes on the way to class.")
    monkeypatch.setattr(svc.ai, "transcribe", transcribe)
    audio = Path(speech_file(audio_dir, "answer.wav", seconds=3)).read_bytes()
    response = post_audio(client, headers, audio)
    assert response.status_code == 200, response.text
    assert response.json() == {"text": "I learned to repair bikes on the way to class.", "needs_review": True}
    assert all(not Path(p).exists() for p in paths + provider_paths)
    detail = client.get(BASE, headers=headers).json()
    assert detail["completed_lessons"] == 0
    assert all(not lesson["saved_answers"] for unit in detail["units"] for lesson in unit["lessons"])
    assert client.get("/v1/me/export", headers=headers).json()["learning"]["lessons"] == []
    # Applying the transcript still requires an explicit, ordinary draft save.
    saved = submit(client, headers, "find.build", {"opening": response.json()["text"]}, action="draft")
    assert saved.status_code == 200 and saved.json()["course"]["completed_lessons"] == 0


@pytest.mark.parametrize("outcome", ["unreadable", "silent", "uncertain", "empty", "long_text", "provider_failure", "too_long"])
def test_dictation_errors_preserve_progress_and_cleanup(client, audio_dir, monkeypatch, outcome):
    headers = signup(client)
    svc = client.app.state.services
    monkeypatch.setattr(svc.ai, "demo", False)
    paths = capture_uploads(monkeypatch)
    audio = Path(speech_file(audio_dir, "answer.wav", seconds=3)).read_bytes()
    if outcome == "unreadable":
        audio = b"not audio"
    if outcome == "silent":
        audio = wav_bytes(np.zeros(16000 * 3))
    if outcome == "too_long":
        monkeypatch.setattr("app.services.learning_dictation.ffmpeg.probe_duration", lambda path: 150)

    def transcribe(*args, **kwargs):
        if outcome == "provider_failure":
            raise AIUnavailableError("test outage")
        if outcome == "uncertain":
            return TranscriptionResult("Maybe words", avg_logprob=-1.5)
        if outcome == "long_text":
            return TranscriptionResult("x" * 2001)
        return TranscriptionResult("")
    monkeypatch.setattr(svc.ai, "transcribe", transcribe)
    response = post_audio(client, headers, audio)
    assert response.status_code == (503 if outcome == "provider_failure" else 422), response.text
    assert all(not Path(p).exists() for p in paths)
    assert client.get(BASE, headers=headers).json()["completed_lessons"] == 0
