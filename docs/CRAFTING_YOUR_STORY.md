# Crafting Your Story

The first named course in Comlogue's learning catalog. A learner finds it in **Courses** or **Practice**, chooses **Networking** or **Interview prep**, and follows a path of 16 short steps. The course is recommended for the conversational, interviews and storytelling goals. Existing goal-based practice remains available.

## What the learner sees

1. A course card: “Crafting Your Story: Tell a story that opens a conversation.”
2. A learning path with four units, completed checkmarks and a suggested next step. Every lesson is available to explore from the start. No lost hearts, streak punishment or artificial ability percentage.
3. A small lesson and a check with an explanation; wrong answers invite another try.
4. A writing exercise with saved drafts and earlier story notes available for reference.
5. A voice conversation with Alex, using Comlogue's existing consent, audio checks, evidence-linked feedback and retries. A usable completed attempt is required to complete a speaking lesson; the target does not have to be mastered on the first attempt.
6. A real-world task with a short reflection. Recording another person is unnecessary. Reflections are self-reports, not independently verified performance evidence.

The interactive screen preview is `docs/previews/crafting-your-story.html`. It uses the actual content, permits exploring any step, and stores only preview state in the viewer's browser. It cannot record, call AI, or update app progress. Generate it with `python backend/scripts/build_story_preview.py`.

## Feedback becomes a learning loop

After an assessable course speaking attempt, the feedback screen places a real-world practice card immediately after the existing “Next time” suggestion. The practice focus comes from that actual attempt's `one_change` (or its stated target when no change is supplied). The unit supplies a concrete context in which to try it. The existing strengths and linked evidence remain below, and the retry action stays available.

“I tried it — reflect” saves what the learner tried and noticed. It completes only the associated real-life lesson and records a self-reported conversation. Three days later the card invites the learner to apply the skill with a different person or situation. Earlier practice is welcome. The previous reflection remains available for comparison, and every saved conversation schedules the next return. Upcoming and due returns also appear on the course path. These are in-app invitations; no new push-notification behavior is added.

Three days is a pilot scheduling choice, not a validated optimal interval. Course completion and self-reported practice are separate from observed communication improvement. Unusable feedback cannot produce an attempt-derived practice focus. Every lesson remains open regardless of outstanding returns.

The interactive preview includes “Feedback → real life,” a clearly labeled fictional feedback example and a return-visit preview. It cannot assess audio.

## Curriculum

| Unit | Learn | Build | Speak | Try in life |
| --- | --- | --- | --- | --- |
| Find your story | Specific details invite curiosity | Pick a true moment, meaning and opening | A short introduction and follow-up | Arrive early and start one conversation |
| Shape the story | Before, disruption, actions, turning point, after | Write five connected beats | Tell the story and respond to a question | Share a story and ask what stood out |
| Make it land | Pause and choose the point | Keep the takeaway, cut a detour, plan a pause | Retell with relevant detail | Take a comfortable breath before an answer |
| Make it a conversation | Listen to understand | Match the story to the listener's need | Adapt to what the listener says | Be an archaeologist; ask a genuine follow-up |

The diagram illustrates the five story beats. It is not a measured emotional-intensity graph or a required shape for every conversation. Breathing, confidence, charisma and hiring fit are not inferred from a transcript.

## Content adaptation

Adapted from the learning ideas in the supplied **Crafting Your Story** presentation: narrative structure, “nail the corners,” ordinary story prompts, breathing and intention, and listening with interest. Lesson text and all examples were newly written for the app. No personal biography, results claims, photos, email addresses, social handles or original slide assets are included. The source PDF is not committed.

The deck's unexplained “whisper experiment” is not implemented. Colin can supply its steps for a later lesson. Hiring outcomes, the “airport test,” and memorability are not treated as guaranteed or scored results.

## Progress and access

- Each course and practice context has independent saved progress and notes. Switching context does not change the learner's overall goal or reset the other context.
- Completion means the learning activity was done. It does not alter the communication web. Only conversation evidence changes that profile.
- The path recommends an order without locking lessons. Knowledge checks are checked on the server; writing and reflection require nonempty, bounded responses. This validates participation, not the quality of someone's writing.
- Speaking completion checks for a completed, usable attempt owned by that learner in that exact practice context. Unclear audio and pending/failed feedback do not count.
- Reading, quizzes and draft saves do not inflate practice days. Speaking attempts already count through the existing mission flow. Each real-world reflection counts once, even if its save is retried. A new return reflection records another self-reported conversation.
- This first course is free for the pilot, including all eight context-specific speaking practices and their retries. It does not consume the legacy free-mission allowance or unlock other Pro content. No billing products or prices change. Other courses can use `practice_access: existing_plan` to share the existing one-free-mission policy.
- Drafts and progress are included in account export and removed by account deletion.

## Adding courses

`backend/app/domain/content/story_course.py` holds the first definition and `COURSES` registry. Stable IDs are required to preserve progress. A course has contexts, related goals, units, check/write/speak/real-life steps, and context-specific practice scenarios. The catalog API and SwiftUI player do not require a new screen for each course. New lesson types need corresponding server validation and an app renderer.

Practice missions register in the existing mission engine, but are excluded from the legacy goal-track ordering and focus endpoint. No separate AI scoring pipeline is introduced.

## API

All routes require the learner's bearer token.

| Method | Route | Behavior |
| --- | --- | --- |
| GET | `/v1/learning/courses` | Catalog and recommendation, current context, progress |
| GET | `/v1/learning/courses/{course_id}` | Lessons, drafts, availability and mission links |
| POST | `/v1/learning/courses/{course_id}/context` | Save `{context}` |
| POST | `/v1/learning/courses/{course_id}/lessons/{lesson_id}/draft` | Save `{context, answers}` without completing |
| POST | `/v1/learning/courses/{course_id}/lessons/{lesson_id}/complete` | Validate participation/evidence, advance once |
| GET | `/v1/learning/courses/{course_id}/practice/{unit_id}?context=...&attempt_id=...` | Feedback-linked task, last reflection and next suggested return |
| POST | `/v1/learning/courses/{course_id}/practice/{unit_id}` | Save a real conversation with an idempotent request ID; schedule the next invitation |

`learning_enrollments`, `learning_progress` and `learning_practice_entries` are new tables created by the normal database startup. Existing tables and content IDs are retained.

Practice submissions include `context`, `request_id`, optional `source_attempt_id`, and `answers` containing `tried` and `noticed`. Attempt ownership, course, context and unit must match. Entries are included in export and account deletion.

## Review checklist

Run the backend test suite, export API fixtures, run Swift core/contract tests, and build the iOS target. On a simulator, open Courses → Crafting Your Story, switch contexts, answer a check incorrectly and correctly, save a story draft, return to it, complete an audio attempt and revisit the path. Also check large text, VoiceOver labels, dark mode, a failed API request and an unavailable voice service. Live AI quality should be reviewed with real consenting users; demo-mode output is simulated.
