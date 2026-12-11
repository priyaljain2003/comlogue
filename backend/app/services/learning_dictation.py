"""Ephemeral speech-to-text for lesson drafts. Never completes a lesson or assesses the speaker."""
import math
import os
import tempfile

from ..ai.types import AudioHint
from ..audio import ffmpeg, quality
from ..errors import APIError, validation
from ..learning_schemas import LearningDictation
from . import learning, users

MAX_SECONDS = 120
MAX_BYTES = 10 * 1024 * 1024


def validate_target(db, user, course_id, lesson_id, context, field_id):
    course = learning.definition(course_id)
    learning.context_for(db, user, course, context)
    lesson = next((lesson for unit in course["units"] for lesson in unit["lessons"] if lesson["id"] == lesson_id), None)
    if lesson is None or field_id not in {f["id"] for f in lesson["fields"]}:
        raise validation("Choose a written response field in this course.")
    users.require_analysis_consent(user)


def transcribe(svc, user, path):
    if svc.demo_mode:
        raise APIError(503, "dictation_unavailable", "This demo cannot transcribe your voice. Type your answer, or connect a live AI backend to use spoken answers.")
    svc.limiter.check(f"ai:{user.id}", svc.settings.rate_limit_ai_per_hour)
    with tempfile.TemporaryDirectory(prefix="comlogue-dictation-") as tmp:
        wav, mp3 = os.path.join(tmp, "answer.wav"), os.path.join(tmp, "answer.mp3")
        try:
            # Decode only a bounded window, but reject rather than silently truncate longer answers.
            duration = ffmpeg.probe_duration(path)
            if duration is not None and (not math.isfinite(duration) or duration > MAX_SECONDS + 1):
                raise validation("Keep each spoken answer under two minutes, or type the rest.")
            ffmpeg.decode_to_wav16k(path, wav, max_seconds=MAX_SECONDS + 2)
            samples = ffmpeg.read_wav(wav)
            if len(samples) / ffmpeg.SAMPLE_RATE > MAX_SECONDS + 1:
                raise validation("Keep each spoken answer under two minutes, or type the rest.")
            report = quality.analyze(samples, min_speech_seconds=0.5)
            if report.usable == "no":
                raise validation("We couldn't hear a clear answer. Move closer to the microphone and try again, or type it.")
            ffmpeg.encode_mp3(wav, mp3)
        except ffmpeg.AudioDecodeError as exc:
            raise validation("We couldn't read that audio. Record your answer again, or type it.") from exc
        result = svc.ai.transcribe(mp3, language=users.language(user), prompt=None, hint=AudioHint(wav_path=wav))
    text = result.text.strip()
    if not text or (result.avg_logprob is not None and result.avg_logprob < -1.3):
        raise validation("We couldn't transcribe that reliably. Please record it again or type your answer.")
    if len(text) > 2000:
        raise validation("That answer is too long for this field. Try a shorter recording or type up to 2,000 characters.")
    return LearningDictation(text=text)
