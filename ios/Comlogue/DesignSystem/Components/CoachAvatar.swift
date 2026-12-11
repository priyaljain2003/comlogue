import SwiftUI

/// An expressive illustration, not a video of a real person. Motion follows audio state, not inferred emotion.
struct CoachAvatar: View {
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    var speaking = false
    var listening = false
    var thinking = false
    var level: Double = 0
    var color: Color = Theme.indigo

    private var status: String {
        if speaking { return "Speaking" }
        if listening { return "Listening" }
        if thinking { return "Thinking" }
        return "Ready when you are"
    }

    var body: some View {
        VStack(spacing: 8) {
            TimelineView(.animation(minimumInterval: 0.12, paused: reduceMotion || !speaking)) { context in
                let wave = (sin(context.date.timeIntervalSinceReferenceDate * 14) + 1) / 2
                let mouth = speaking ? (reduceMotion ? 8.0 : 5 + wave * 12) : 4
                ZStack {
                    Circle().fill(color.opacity(0.09))
                    Circle().stroke(color.opacity(listening ? 0.6 : 0.16), lineWidth: listening ? 4 : 2)
                        .padding(4)
                        .scaleEffect(listening && !reduceMotion ? 0.95 + min(max(level, 0), 1) * 0.05 : 1)
                    Ellipse().fill(color.opacity(0.3)).frame(width: 105, height: 52).offset(y: 48)
                    RoundedRectangle(cornerRadius: 30).fill(color).frame(width: 96, height: 100).offset(y: -8)
                    VStack(spacing: 20) {
                        HStack(spacing: 30) {
                            Capsule().fill(.white).frame(width: 7, height: 12)
                            Capsule().fill(.white).frame(width: 7, height: 12)
                        }
                        Capsule().fill(.white).frame(width: speaking ? 23 : 28, height: mouth)
                    }.offset(y: -7)
                }.frame(width: 154, height: 154)
            }.accessibilityHidden(true)
            Text(status).font(.caption.weight(.semibold)).foregroundStyle(color)
        }
        .accessibilityElement(children: .ignore)
        .accessibilityLabel("AI coach. \(status)")
    }
}

/// Optional spoken question; captions and all controls remain available without sound.
@MainActor
struct LearningCoachPrompt: View {
    @Environment(AppModel.self) private var app
    let question: String
    @State private var speech = SpeechFallback()

    var body: some View {
        HStack(alignment: .center, spacing: 16) {
            CoachAvatar(speaking: speech.isSpeaking).scaleEffect(0.6).frame(width: 94, height: 112)
            VStack(alignment: .leading, spacing: 10) {
                Text("Alex · AI learning coach").font(.caption).foregroundStyle(Theme.inkSecondary)
                Text(question).font(.headlineRounded).foregroundStyle(Theme.ink)
                Button {
                    if speech.isSpeaking { speech.stop() }
                    else { app.player.stop(); app.speech.stop(); speech.speak(question, languageCode: app.speechLanguage) }
                } label: {
                    Label(speech.isSpeaking ? "Stop reading" : "Hear the question", systemImage: speech.isSpeaking ? "stop.fill" : "speaker.wave.2.fill")
                        .font(.subheadline.weight(.semibold))
                }
            }
        }.card()
            .onDisappear { speech.stop() }
    }
}
