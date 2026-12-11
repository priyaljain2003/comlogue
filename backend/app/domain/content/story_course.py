"""Original course adaptation of the learning ideas in Crafting Your Story.

No biography, client claims, contact details, personal photos or slide assets are included.
Examples are fictional. The whisper experiment is omitted: the deck names it without teaching it.
Content is data so additional courses can use the same lesson player and progress API.
"""

COURSE_ID = "crafting_your_story"
CONTEXTS = {"networking": "Networking", "interviews": "Interview prep"}


def field(id, label, hint):
    return {"id": id, "label": label, "hint": hint}


def check(id, title, teaching, question, choices, answer, explanation):
    return {"id": id, "kind": "check", "title": title, "minutes": 2, "teaching": teaching,
            "question": question, "choices": [{"id": str(i), "text": t} for i, t in enumerate(choices)],
            "answer": str(answer), "explanation": explanation, "fields": []}


def write(id, title, teaching, fields, example=""):
    return {"id": id, "kind": "write", "title": title, "minutes": 3, "teaching": teaching,
            "fields": fields, "example": example}


def speak(id, title, teaching):
    return {"id": id, "kind": "speak", "title": title, "minutes": 3,
            "teaching": teaching, "fields": []}


def real(id, title, teaching):
    return {"id": id, "kind": "real_life", "title": title, "minutes": 2,
            "teaching": teaching + " Reflection takes about two minutes; do the conversation in your own time. "
            "No recording is needed. Leave out other people's names and private details.",
            "fields": [field("tried", "What did you try?", "Describe the moment and your action."),
                       field("noticed", "What did you notice?", "What did they say or do? What will you try next?")]}


UNITS = [
    {"id": "find", "title": "Find your story", "subtitle": "Give someone a reason to ask another question.",
     "dimension": "clarity", "lessons": [
        check("find.notice", "Give them something to remember",
              "A list of titles tells someone where you have been. A small, specific moment helps them understand "
              "what matters to you. Choose one true detail that invites curiosity. You do not need a dramatic life story.",
              "Which introduction gives a new acquaintance a useful opening for a follow-up?",
              ["I am passionate, driven and a great team player.",
               "I work in operations. I got interested in it when I helped a neighborhood cafe fix its morning queue.",
               "Let me take you through every position I have held."], 1,
              "The cafe detail gives the listener something concrete to ask about. Memorable does not have to mean impressive."),
        write("find.build", "Pick one small moment",
              "Start with an ordinary question: Where did you grow up? What do you do? How did you meet someone? "
              "Choose a moment you are comfortable sharing and one thing you want the listener to understand.",
              [field("moment", "The moment", "A real experience, small enough to describe in a few sentences."),
               field("meaning", "What it says about you", "Curiosity, persistence, care, or another quality, backed by the moment."),
               field("opening", "Your opening line", "Introduce the moment in plain language.")],
              "I started fixing bikes because mine kept breaking on the way to class. Now I help at a community repair day."),
        speak("find.say", "Your first 30 seconds",
              "Use your opening and one specific detail. Aim for about 30 seconds, then leave space for a response. "
              "The timer is a guide. Speak naturally rather than memorizing the example."),
        real("find.try", "Start one small conversation",
             "Arrive ten minutes early to a class, meeting or shared activity. Introduce yourself to one person "
             "with one specific detail, then ask about them. A chat with someone you already know also counts."),
    ]},
    {"id": "shape", "title": "Shape the story", "subtitle": "Make each event lead to the next.",
     "dimension": "storytelling", "lessons": [
        check("shape.notice", "Five beats, one clear change",
              "Try five beats: before (the usual situation), disruption (what changed), actions (what you did because "
              "of it), turning point (the decisive moment), and after (what is different now). Focus on the corners: "
              "what changed, what resolved it, and what followed. This is a scaffold, not a formula for every answer.",
              "Which sentence connects an event to an action, rather than simply listing what happened next?",
              ["Then we held a meeting. Then I made a slide.",
               "Because nobody knew who owned the task, I made a shared checklist with one owner for each step.",
               "It was a very important and exciting project."], 1,
              "'Because' explains why the action followed. The listener can follow your reasoning as well as the timeline."),
        write("shape.build", "Build your five beats",
              "Use the moment you chose earlier. Write one sentence per beat. Keep the detail that explains "
              "the change. An unresolved story can end with what you learned or what you will try next.",
              [field("before", "Before", "Every day / At first..."),
               field("disruption", "Disruption", "Then one day..."),
               field("actions", "Actions", "Because of that, I..."),
               field("turning", "Turning point", "Until finally..."),
               field("after", "After", "From then on / What I learned...")],
              "Our club kept missing deadlines. When a venue canceled, we had two days to rebuild the event. "
              "I split the work into small jobs and asked each person what they could own. By the next evening, "
              "every job had an owner. We now agree on owners before setting a date."),
        speak("shape.say", "Tell the story out loud",
              "Tell your story in about 60 to 90 seconds. Make the disruption, your response, and what changed "
              "easy to follow. Respond to the listener's question rather than restarting the entire story."),
        real("shape.try", "Tell it to a real listener",
             "Share a short story when it fits naturally. Afterwards, ask what stood out or what was unclear. "
             "Notice where you added context or had to explain a connection. You can ask a friend to practice with you."),
    ]},
    {"id": "land", "title": "Make it land", "subtitle": "Focus on the message you want to give.",
     "dimension": "concision", "lessons": [
        check("land.notice", "Pause, then choose your point",
              "Before answering, try a comfortable breath and a brief pause. Decide what you want the listener "
              "to understand. Give that message your attention instead of monitoring how you look. A pause is an "
              "experiment you can notice, not a required duration or a test of confidence.",
              "Someone asks an unexpected question. Which response gives you room to be deliberate?",
              ["Start immediately and work out the point while talking.",
               "Pause briefly, choose one relevant point, and give an example.",
               "Speak faster so you can include every detail."], 1,
              "A short pause can give you room to choose your point. Natural pauses and filler words do not automatically make an answer worse."),
        write("land.build", "Choose what stays",
              "Return to your story. Keep the details needed to understand the change and remove a detour. "
              "Choose a natural place to pause. A shorter story is useful only if the meaning still comes through.",
              [field("point", "The one thing to remember", "What should this listener take away?"),
               field("cut", "One detail you can leave out", "A detail that does not explain the situation, action or result."),
               field("pause", "Where you will pause", "For example, before the turning point or before answering a follow-up.")]),
        speak("land.say", "Retell it with intention",
              "Try the same story again with one detour removed. Take your planned pause and give the ending "
              "room to land. Feedback focuses on the clarity of the takeaway, not on inferring confidence or measuring your breathing."),
        real("land.try", "Take a breath before answering",
             "In your next conversation, try one comfortable breath before an answer and lead with your point. "
             "Notice what happened. Repeat it in another conversation if it was useful."),
    ]},
    {"id": "connect", "title": "Make it a conversation", "subtitle": "Be interested, then make your story relevant.",
     "dimension": "listening", "lessons": [
        check("connect.notice", "Listen for the next question",
              "Listen to understand, instead of lining up your response. Pick up something the other person "
              "actually said, ask a relevant follow-up, and let their answer guide what you share. Relevance "
              "means choosing a truthful example that addresses their interest, not saying whatever will impress them.",
              "Someone says, 'I changed teams because I wanted more hands-on work.' What follows their lead?",
              ["I changed teams too. Here is my whole story.",
               "What kind of hands-on work were you hoping to do?",
               "Nice. What is your five-year plan?"], 1,
              "The follow-up builds on their stated reason. It opens space to understand them before choosing a story of your own."),
        write("connect.build", "Same story, different listener",
              "Imagine the listener's question first. Choose the part of your story that speaks to it. "
              "A coffee chat may need a brief opening and a question; an interviewer may need your specific action and result.",
              [field("need", "What is this listener asking about?", "Use their actual words or a realistic question."),
               field("detail", "Which part of your story helps?", "One relevant, truthful detail."),
               field("question", "Your follow-up question", "Something that builds on what they shared.")]),
        speak("connect.say", "Follow the person, not a script",
              "Listen to the opening. Ask a connected question or acknowledge the need before sharing a relevant "
              "piece of your story. Adapt after the reply. You do not have to fit every story beat into every turn."),
        real("connect.try", "Be an archaeologist",
             "In one conversation this week, uncover a detail with a genuine follow-up instead of preparing your "
             "next answer. If it feels useful, try this with up to five people over the week. Write down one thing "
             "you learned and one habit to keep. Revisit your story in a few days and try a different listener."),
    ]},
]

from .story_exercises import enrich_lessons  # noqa: E402

enrich_lessons(UNITS, check)

# Return tasks vary the listener and situation while retaining the skill from the feedback.
for unit, prompt in zip(UNITS, [
    "Introduce yourself to a different person, using one true detail. Apply your feedback focus, then ask about them. What did their response tell you?",
    "Tell a different small story to a different listener. Apply your feedback focus, then ask what they understood or what needed context.",
    "In a different conversation, choose one point before answering. Apply your feedback focus and notice whether the listener needed clarification.",
    "Ask a genuine follow-up in a new conversation. Use what this person actually said and let their reply change what you say next.",
], strict=True):
    unit["return_prompt"] = prompt + " No recording is needed. Leave out names and private details."

PRACTICE = {
    "networking": [
        ("A new acquaintance", "Hey, I don't think we've met. What brings you here?",
         "Ask a curious follow-up about a specific detail they actually shared.", "What got you interested in that?",
         "Introduce yourself with one specific detail, then leave room for the other person."),
        ("A curious peer", "You mentioned that experience earlier. What happened?",
         "Ask about the link between their action and the outcome, using what they said.", "What changed because of what you did?",
         "Make the starting situation, disruption, your response, turning point and aftermath understandable; do not force all five into a short follow-up."),
        ("A coffee-chat partner", "What is one experience that changed how you approach things?",
         "Ask for the one takeaway if unclear; otherwise ask a natural follow-up about their story.", "What do you do differently now?",
         "Give a clear takeaway supported by relevant details; leave out detours. Do not infer breathing, confidence or personality from the transcript."),
        ("A new acquaintance", "I recently changed roles because I missed working directly with customers. I'm still figuring it out.",
         "Answer their question concretely, or gently redirect if they did not acknowledge your interest in customer work.",
         "I wanted to hear customers' questions directly. Have you had an experience like that?",
         "Respond to the listener's stated interest in customer work, ask a connected follow-up, and make any story you share relevant to it."),
    ],
    "interviews": [
        ("An interviewer", "To start, tell me a little about yourself and what interests you about this kind of work.",
         "Ask for one concrete detail about their interest, based on their answer.", "What experience sparked that interest?",
         "Give a short, relevant introduction with a concrete experience behind the interest you describe."),
        ("An interviewer", "Tell me about a time something did not go to plan and what you did about it.",
         "Ask a follow-up about the candidate's own action or what changed, based on their story.", "What was your own contribution to that outcome?",
         "Connect the situation, disruption, your own actions, turning point and result or learning; distinguish your contribution from the team's."),
        ("An interviewer", "What did you learn from that experience, and how have you applied it since?",
         "Ask for one example of the learning applied, using their stated takeaway.", "Can you give a specific example of applying that?",
         "State one learning and support it with a relevant example. Avoid unrelated details; do not infer breathing, confidence or personality from the transcript."),
        ("An interviewer", "This role means helping people make sense of complicated information. Which experience would help you do that?",
         "Ask a follow-up grounded in the candidate's example about how they adapted to the other person's needs.",
         "How did you find out what the other person needed explained?",
         "Address the stated need to explain complicated information with a relevant truthful experience, then adapt to the follow-up."),
    ],
}

STORY_COURSE = {"id": COURSE_ID, "title": "Crafting Your Story",
                "subtitle": "Tell a story that opens a conversation.", "symbol": "sparkles",
                "description": "Turn an everyday experience into a clear story, practice it with a listener, "
                "and take it into everyday conversations. Four units, at your own pace. Free introductory course.",
                "contexts": CONTEXTS, "units": UNITS, "practice": PRACTICE,
                "related_tracks": ("conversational", "interviews", "storytelling"),
                "practice_access": "free"}

# A catalog is independent of goal tracks. Add a new definition here to offer another course.
COURSES = {COURSE_ID: STORY_COURSE}


def register_practice(modules, missions, ModuleDef, MissionDef, PartnerDef):
    """Use the existing voice, evidence, retry and consent flows without replacing any goal track."""
    for course in COURSES.values():
        for context, scenarios in course["practice"].items():
            for index, (unit, scenario) in enumerate(zip(course["units"], scenarios, strict=True), start=1):
                role, opening, follow_up, fallback, target = scenario
                module_id = f"{course['id']}.{context}.{unit['id']}"
                lesson = next(x for x in unit["lessons"] if x["kind"] == "speak")
                mission = MissionDef(
                    id=f"{module_id}.practice", module_id=module_id,
                    track_id="interviews" if context == "interviews" else "conversational",
                    type="learn_and_try", title=lesson["title"], minutes=lesson["minutes"],
                    context=f"{course['title']}: {course['contexts'][context]}. {lesson['teaching']}",
                    suggested_seconds=30 if index == 1 else 90,
                    steps=("Use the story or idea you built in the lesson.", "Listen, answer, then adapt to the follow-up.",
                           "Review one strength and one change. Try again whenever you like."),
                    partner=PartnerDef(name="Alex", role=role, voice="marin", symbol="person.wave.2",
                                       color_hex="#5146E6", character=f"Alex, {role.lower()}. Be curious and specific, never grade hiring fit.",
                                       opening=opening, follow_up=follow_up, follow_up_fallback=fallback))
                module = ModuleDef(id=module_id, track_id=mission.track_id, index=index,
                                   title=unit["title"], dimension=unit["dimension"], target_behavior=target,
                                   summary=unit["subtitle"], why_it_matters=lesson["teaching"],
                                   example_text=next(x for x in unit["lessons"] if x["kind"] == "write").get("example") or "I used to give every detail. Now I ask what the listener needs first, then choose one example.",
                                   example_explanation="An illustrative example, not a script to memorize. Use a truthful experience of your own.",
                                   missions=(mission,))
                modules[module.id] = module
                missions[mission.id] = mission


def practice_course(mission_id):
    for course in COURSES.values():
        for context in course["contexts"]:
            for unit in course["units"]:
                if mission_id == f"{course['id']}.{context}.{unit['id']}.practice":
                    return course
    return None
