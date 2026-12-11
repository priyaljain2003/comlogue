import SwiftUI

/// Every open course response can be typed or dictated. Transcription is reviewed before touching the draft.
@MainActor
struct LearningSpokenInput: View {
    let courseId: String
    let lessonId: String
    let context: String
    let fieldId: String
    let label: String
    let hint: String
    var example: String? = nil
    @Binding var text: String
    @State private var showVoice = false

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text(label).font(.headlineRounded)
            Text(hint).font(.caption).foregroundStyle(Theme.inkSecondary)
            if let example {
                Text("Example: \(example)").font(.subheadline).foregroundStyle(Theme.inkSecondary)
                    .padding(12).background(Theme.indigo.opacity(0.05), in: RoundedRectangle(cornerRadius: 12))
            }
            TextField("Your own answer…", text: $text, axis: .vertical)
                .lineLimit(3...8).padding(14).background(Theme.surface, in: RoundedRectangle(cornerRadius: 14))
                .accessibilityLabel(label)
                .onChange(of: text) { _, value in if value.count > 2000 { text = String(value.prefix(2000)) } }
            Button { showVoice = true } label: {
                Label("Speak my answer", systemImage: "mic.fill").font(.subheadline.weight(.semibold))
            }
        }.sheet(isPresented: $showVoice) {
            LearningDictationSheet(courseId: courseId, lessonId: lessonId, context: context,
                                   fieldId: fieldId, question: "\(label). \(hint)", answer: $text)
        }
    }
}

@MainActor
private struct LearningDictationSheet: View {
    @Environment(AppModel.self) private var app
    @Environment(\.dismiss) private var dismiss
    @Environment(\.scenePhase) private var scenePhase
    let courseId: String
    let lessonId: String
    let context: String
    let fieldId: String
    let question: String
    @Binding var answer: String
    @State private var recorder = AudioRecorder()
    @State private var speech = SpeechFallback()
    @State private var transcript: String?
    @State private var error: String?
    @State private var busy = false
    @State private var starting = false
    @State private var work: Task<Void, Never>?
    @State private var hasAppeared = false

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 18) {
                    CoachAvatar(speaking: speech.isSpeaking, listening: recorder.state == .recording,
                                thinking: busy, level: recorder.level)
                        .frame(maxWidth: .infinity)
                    Text("Alex · AI learning coach").font(.caption).foregroundStyle(Theme.inkSecondary)
                    Text(question).font(.title3Rounded)
                    Button(speech.isSpeaking ? "Stop question" : "Hear question again") {
                        if speech.isSpeaking { speech.stop() } else { speech.speak(question, languageCode: app.speechLanguage) }
                    }.disabled(recorder.isActive || busy || starting)
                    if app.isDemo {
                        Text("This demo can read questions aloud, but cannot transcribe your voice. Type your answer, or use your keyboard's dictation. Spoken answers require a live AI backend.")
                            .font(.subheadline).foregroundStyle(Theme.inkSecondary)
                    } else if let draft = transcript {
                        Text("Review what we heard").font(.headlineRounded)
                        TextField("Your transcript", text: Binding(get: { transcript ?? "" }, set: { transcript = String($0.prefix(2000)) }), axis: .vertical)
                            .lineLimit(4...10).textFieldStyle(.roundedBorder)
                        Text("Fix any words before using this answer. Nothing has been submitted or scored.")
                            .font(.caption).foregroundStyle(Theme.inkSecondary)
                        Button(answer.isEmpty ? "Use this answer" : "Replace my written answer") {
                            answer = draft.trimmingCharacters(in: .whitespacesAndNewlines)
                            dismiss()
                        }.buttonStyle(.primaryPill).disabled(draft.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                        if !answer.isEmpty {
                            Button("Add to my written answer") { answer += "\n" + draft; dismiss() }
                                .buttonStyle(.secondaryPill).disabled(answer.count + draft.count + 1 > 2000 || draft.isEmpty)
                        }
                        Button("Record again") { transcript = nil; recorder.discard(); error = nil }
                    } else {
                        Text("Record just your answer, up to 2 minutes. Audio is sent to Comlogue's AI provider for transcription. Review the text before adding it; Comlogue discards this audio after processing.")
                            .font(.caption).foregroundStyle(Theme.inkSecondary)
                        if AudioPermission.isDenied { MicrophoneAccessBanner() }
                        if recorder.isActive || recorder.state == .finished {
                            Text("\(Int(recorder.elapsed)) / 120 seconds").monospacedDigit().font(.headlineRounded)
                        }
                        if let notice = recorder.notice { Text(notice).font(.caption).foregroundStyle(Theme.inkSecondary) }
                        if busy {
                            ProgressView("Turning your answer into text…")
                        } else if recorder.isActive || recorder.state == .finished {
                            Button(recorder.isActive ? "Stop & review transcript" : "Transcribe answer") {
                                work = Task { await transcribe() }
                            }.buttonStyle(.primaryPill)
                            if recorder.isActive {
                                Button(recorder.state == .paused ? "Resume recording" : "Pause recording") { recorder.togglePause() }
                            }
                            Button("Discard recording") { recorder.discard(); error = nil }
                        } else {
                            Button { work = Task { await start() } } label: {
                                Label(starting ? "Opening microphone…" : "Start speaking", systemImage: "mic.fill")
                            }.buttonStyle(.primaryPill).disabled(starting)
                        }
                    }
                    if let error { Text(error).foregroundStyle(Theme.danger).font(.subheadline) }
                }.padding(Theme.gutter)
            }.screenBackground()
                .navigationTitle("Speak your answer").navigationBarTitleDisplayMode(.inline)
                .toolbar { ToolbarItem(placement: .topBarTrailing) { Button("Cancel") { dismiss() } } }
        }
        .onAppear {
            guard !hasAppeared else { return }
            hasAppeared = true
            app.player.stop(); app.speech.stop()
            speech.speak(question, languageCode: app.speechLanguage)
        }
        .onDisappear { work?.cancel(); speech.stop(); recorder.discard() }
        .onChange(of: scenePhase) { _, phase in
            if phase != .active { speech.stop(); recorder.pause() }
        }
        .onChange(of: recorder.elapsed) { _, value in
            if value >= 120 && recorder.isActive {
                recorder.stop()
                error = "Two-minute limit reached. Review this answer before recording more."
            }
        }
    }

    private func start() async {
        starting = true
        defer { starting = false }
        speech.stop(); error = nil
        let success = await recorder.start()
        if Task.isCancelled { recorder.discard(); return }
        if !success { error = recorder.lastError }
        if scenePhase != .active { recorder.pause() }
    }

    private func transcribe() async {
        guard !busy, let url = recorder.stop() else { return }
        busy = true; error = nil
        defer { busy = false }
        do {
            let file = try UploadFile.audio(at: url)
            let result = try await app.api.dictateLearningAnswer(courseId: courseId, lessonId: lessonId,
                context: context, fieldId: fieldId, file: file)
            guard !Task.isCancelled else { return }
            transcript = result.text
            recorder.discard()
        } catch {
            if !Task.isCancelled { self.error = error.userMessage }
        }
    }
}
