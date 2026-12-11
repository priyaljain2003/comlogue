import SwiftUI

/// Feedback -> a real conversation -> reflection -> a return with a different listener.
/// These are self-reported attempts, separate from assessed communication skills.
struct LearningPracticeCard: View {
    let practice: LearningPractice
    var showFocus = true
    var onSaved: (() async -> Void)?
    @State private var updated: LearningPractice?
    @State private var showReflection = false

    private var current: LearningPractice { updated ?? practice }

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Label(current.completedConversations == 0 ? "Take this into your next conversation" : "Try it with someone different",
                  systemImage: "figure.walk")
                .font(.headlineRounded).foregroundStyle(Theme.indigo)
            if showFocus {
                Text("Your practice focus").font(.caption.weight(.semibold)).foregroundStyle(Theme.inkSecondary)
                Text(current.focus).font(.subheadline).foregroundStyle(Theme.ink)
            }
            Text(current.prompt).font(.body).foregroundStyle(Theme.ink)
            if let due = current.dueAt {
                Label(current.isDue ? "Ready to revisit when you are" : "Suggested return: \(due.formatted(date: .abbreviated, time: .omitted))",
                      systemImage: "arrow.clockwise")
                    .font(.subheadline.weight(.semibold)).foregroundStyle(Theme.mint)
                Text("An invitation, not a deadline. You can practise earlier or keep exploring lessons.")
                    .font(.caption).foregroundStyle(Theme.inkSecondary)
            } else {
                Text("After you reflect, this skill returns here in three days with a new conversation to try.")
                    .font(.caption).foregroundStyle(Theme.inkSecondary)
            }
            if let previous = current.previousReflection {
                DisclosureGroup("Your last real-world reflection") {
                    VStack(alignment: .leading, spacing: 8) {
                        if let focus = previous["focus"] { Text("Focus: \(focus)") }
                        if let tried = previous["tried"] { Text("You tried: \(tried)") }
                        if let noticed = previous["noticed"] { Text("You noticed: \(noticed)") }
                    }.font(.subheadline).foregroundStyle(Theme.inkSecondary).padding(.top, 8)
                }
            }
            Button(current.completedConversations == 0 ? "I tried it — reflect" : "Reflect on another conversation") {
                showReflection = true
            }.buttonStyle(.secondaryPill)
            Text("Self-reported practice. Completing it does not increase your communication score.")
                .font(.caption).foregroundStyle(Theme.inkSecondary)
        }
        .card(background: Theme.indigo.opacity(0.06))
        .sheet(isPresented: $showReflection) {
            LearningPracticeReflection(practice: current) { value in
                updated = value
                await onSaved?()
            }
        }
    }
}

private struct LearningPracticeReflection: View {
    @Environment(AppModel.self) private var app
    @Environment(\.dismiss) private var dismiss
    let practice: LearningPractice
    let onSaved: (LearningPractice) async -> Void
    @State private var tried = ""
    @State private var noticed = ""
    @State private var requestId = UUID().uuidString
    @State private var saving = false
    @State private var error: String?

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 16) {
                    Text("How did it go in real life?").font(.display).foregroundStyle(Theme.ink)
                    Text(practice.focus).font(.subheadline).foregroundStyle(Theme.inkSecondary)
                    LearningSpokenInput(courseId: practice.courseId, lessonId: "\(practice.unitId).try", context: practice.context,
                        fieldId: "tried", label: "What did you try?", hint: "Name the situation and the action you took.",
                        example: "Before class, I introduced myself with one detail, then asked about them.", text: $tried)
                        .disabled(saving)
                    LearningSpokenInput(courseId: practice.courseId, lessonId: "\(practice.unitId).try", context: practice.context,
                        fieldId: "noticed", label: "What did you notice?", hint: "What did they say or do? What will you try next?",
                        example: "They asked about the detail. Next time I'll leave more space for their answer.", text: $noticed)
                        .disabled(saving)
                    Text("No recording needed. Leave out names and private details. Your account of the conversation is a reflection, not an assessment.")
                        .font(.caption).foregroundStyle(Theme.inkSecondary)
                    if let error { Text(error).foregroundStyle(Theme.danger) }
                    Button {
                        Task { await save() }
                    } label: {
                        if saving { ProgressView() } else { Text("Save & revisit in three days") }
                    }.buttonStyle(.primaryPill)
                        .disabled(saving || tried.trimmingCharacters(in: .whitespacesAndNewlines).count < 10
                                  || noticed.trimmingCharacters(in: .whitespacesAndNewlines).count < 10)
                }.padding(Theme.gutter)
            }.screenBackground()
                .toolbar { ToolbarItem(placement: .topBarTrailing) { Button("Close") { dismiss() }.disabled(saving) } }
        }.interactiveDismissDisabled(saving)
    }

    private func save() async {
        saving = true
        error = nil
        defer { saving = false }
        do {
            let value = try await app.api.recordLearningPractice(courseId: practice.courseId, unitId: practice.unitId,
                body: LearningPracticeSubmission(context: practice.context, answers: ["tried": tried, "noticed": noticed],
                                                  requestId: requestId, sourceAttemptId: practice.sourceAttemptId))
            await onSaved(value)
            await app.refreshProgress()
            Haptics.success()
            dismiss()
        } catch { self.error = error.userMessage }
    }
}

/// Only named-course attempts have this panel. Unusable audio never produces a feedback-derived task.
struct LearningFeedbackPractice: View {
    @Environment(AppModel.self) private var app
    let missionId: String
    let attemptId: String
    var showFocus = false
    @State private var practice: LearningPractice?
    @State private var error: String?
    private var parts: [String] { missionId.split(separator: ".").map(String.init) }

    var body: some View {
        Group {
            if let practice {
                LearningPracticeCard(practice: practice, showFocus: showFocus)
            } else if let error {
                VStack(alignment: .leading) {
                    Text(error).font(.footnote).foregroundStyle(Theme.inkSecondary)
                    Button("Reload real-world practice") { Task { await load() } }
                }
            } else if parts.count == 4 {
                ProgressView("Finding your next practice…")
            }
        }.task(id: attemptId) { await load() }
    }

    private func load() async {
        guard parts.count == 4 else { return }
        do {
            practice = try await app.api.learningPractice(courseId: parts[0], unitId: parts[2], context: parts[1], attemptId: attemptId)
            error = nil
        } catch { self.error = "Your feedback is saved. The real-world task couldn't load yet." }
    }
}
