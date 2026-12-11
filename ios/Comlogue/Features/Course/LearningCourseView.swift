import SwiftUI

/// Reusable catalog: courses are separate from the learner's overall goal and communication profile.
struct LearningCatalogSection: View {
    @Environment(AppModel.self) private var app
    @State private var courses: [LearningCourseSummary] = []
    @State private var error: String?
    @State private var loaded = false

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("Learn, then try it in life").font(.title3Rounded).foregroundStyle(Theme.ink)
            if let error {
                Text(error).font(.footnote).foregroundStyle(Theme.inkSecondary)
                Button("Reload courses") { Task { await load() } }
            } else if !loaded {
                ProgressView("Loading courses…")
            }
            ForEach(courses) { course in
                NavigationLink {
                    LearningCourseView(courseId: course.id)
                } label: {
                    VStack(alignment: .leading, spacing: 12) {
                        Label(course.recommendation, systemImage: course.symbol)
                            .font(.caption.weight(.semibold)).foregroundStyle(Theme.indigo)
                        Text(course.title).font(.titleRounded).foregroundStyle(Theme.ink)
                        Text(course.subtitle).font(.subheadline).foregroundStyle(Theme.inkSecondary)
                        Text(course.contexts.map(\.title).joined(separator: " · "))
                            .font(.caption).foregroundStyle(Theme.inkSecondary)
                        HStack {
                            Text(course.completedLessons == 0 ? "\(course.totalLessons) short steps" : "\(course.completedLessons) of \(course.totalLessons) steps complete")
                                .font(.footnote)
                            Spacer()
                            Label(course.nextLessonId == nil ? "Revisit" : (course.completedLessons == 0 ? "Explore" : "Continue"), systemImage: "arrow.right")
                                .font(.subheadline.weight(.bold))
                        }
                        .foregroundStyle(Theme.indigo)
                    }
                    .multilineTextAlignment(.leading)
                    .card(background: Theme.surface)
                }
                .buttonStyle(.pressableCard)
            }
        }
        .task(id: app.dataVersion) { await load() }
    }

    private func load() async {
        do {
            courses = try await app.api.learningCatalog().courses
            loaded = true
            error = nil
        } catch {
            self.error = "Courses couldn't load. Try again when you're connected."
        }
    }
}

@MainActor @Observable
final class LearningCourseModel {
    let courseId: String
    var course: LearningCourse?
    var error: String?
    var busy = false

    init(courseId: String) { self.courseId = courseId }

    func load(_ app: AppModel) async {
        do { course = try await app.api.learningCourse(courseId); error = nil }
        catch { self.error = error.userMessage }
    }

    func changeContext(_ context: String, app: AppModel) async {
        guard !busy, context != course?.selectedContext else { return }
        busy = true
        defer { busy = false }
        do { course = try await app.api.changeLearningContext(courseId, context: context); error = nil }
        catch { self.error = error.userMessage }
    }
}

struct LearningCourseView: View {
    @Environment(AppModel.self) private var app
    let courseId: String
    @State private var model: LearningCourseModel?

    var body: some View {
        Group {
            if let model, let course = model.course {
                LearningCoursePath(model: model, course: course)
            } else if let model, let error = model.error {
                ErrorStateView(message: error) { Task { await model.load(app) } }
            } else { LoadingStateView(title: "Loading your learning path…") }
        }
        .screenBackground()
        .navigationTitle("Your learning path")
        .navigationBarTitleDisplayMode(.inline)
        .task {
            if model == nil { model = LearningCourseModel(courseId: courseId) }
            await model?.load(app)
        }
    }
}

private struct LearningCoursePath: View {
    @Environment(AppModel.self) private var app
    @Bindable var model: LearningCourseModel
    let course: LearningCourse

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 24) {
                VStack(alignment: .leading, spacing: 10) {
                    Eyebrow("A LITTLE, EVERY DAY", color: Theme.indigo)
                    Text(course.title).font(.displayLarge).foregroundStyle(Theme.ink)
                    Text(course.description).font(.subheadline).foregroundStyle(Theme.inkSecondary)
                    Text("Practice for").font(.headlineRounded).padding(.top, 6)
                    HStack {
                        ForEach(course.contexts) { context in
                            Button {
                                Task { await model.changeContext(context.id, app: app) }
                            } label: {
                                Text(context.title).font(.subheadline.weight(.semibold))
                                    .padding(.vertical, 12).frame(maxWidth: .infinity)
                                    .foregroundStyle(context.id == course.selectedContext ? Color.white : Theme.ink)
                                    .background(context.id == course.selectedContext ? Theme.indigo : Theme.surfaceMuted, in: Capsule())
                            }
                            .disabled(model.busy)
                            .accessibilityAddTraits(context.id == course.selectedContext ? .isSelected : [])
                        }
                    }
                    Text("Follow the suggested path or explore any lesson. Each practice option keeps its own progress.").font(.caption).foregroundStyle(Theme.inkSecondary)
                    ProgressView(value: course.completionFraction).tint(Theme.mint).padding(.top, 8)
                    Text("\(course.completedLessons) of \(course.totalLessons) steps complete")
                        .font(.footnote.weight(.semibold)).foregroundStyle(Theme.inkSecondary)
                }
                if let error = model.error { InlineErrorBanner(message: error) { model.error = nil } }
                if let next = course.nextLesson {
                    NavigationLink {
                        LearningLessonView(model: model, lessonId: next.id)
                    } label: {
                        Label(course.completedLessons == 0 ? "Start with a small story" : "Continue: \(next.title)", systemImage: "play.fill")
                    }
                    .buttonStyle(.primaryPill)
                } else {
                    VStack(alignment: .leading, spacing: 8) {
                        Label("Course complete", systemImage: "checkmark.seal.fill").font(.titleRounded).foregroundStyle(Theme.mint)
                        Text("You have practiced a story, its delivery and the listening around it. Try another listener, or revisit a step in a few days.")
                            .font(.subheadline).foregroundStyle(Theme.inkSecondary)
                    }.card()
                }
                if !course.returnPractice.isEmpty {
                    VStack(alignment: .leading, spacing: 12) {
                        Text("Keep it going in real life").font(.titleRounded).foregroundStyle(Theme.ink)
                        ForEach(course.returnPractice) { practice in
                            LearningPracticeCard(practice: practice, onSaved: { await model.load(app) })
                        }
                    }
                }
                ForEach(Array(course.units.enumerated()), id: \.element.id) { index, unit in
                    VStack(alignment: .leading, spacing: 12) {
                        Eyebrow("UNIT \(index + 1)", color: Theme.indigo)
                        Text(unit.title).font(.titleRounded).foregroundStyle(Theme.ink)
                        Text(unit.subtitle).font(.subheadline).foregroundStyle(Theme.inkSecondary)
                        ForEach(Array(unit.lessons.enumerated()), id: \.element.id) { step, lesson in
                            NavigationLink {
                                LearningLessonView(model: model, lessonId: lesson.id)
                            } label: {
                                lessonNode(lesson, number: index * 4 + step + 1)
                            }
                            .buttonStyle(.plain)
                            .disabled(lesson.isLocked)
                        }
                    }
                    .card()
                }
                Text(course.progressNote).font(.caption).foregroundStyle(Theme.inkSecondary)
            }.padding(Theme.gutter)
        }
        .refreshable { await model.load(app) }
    }

    private func lessonNode(_ lesson: LearningLesson, number: Int) -> some View {
        HStack(spacing: 14) {
            ZStack {
                Circle().fill(lesson.isCompleted ? Theme.mint : (lesson.isLocked ? Theme.surfaceMuted : Theme.indigo))
                if lesson.isCompleted || lesson.isLocked {
                    Image(systemName: lesson.isCompleted ? "checkmark" : "lock.fill")
                } else { Text("\(number)").font(.headlineRounded) }
            }
            .foregroundStyle(lesson.isLocked ? Theme.inkTertiary : .white)
            .frame(width: 48, height: 48)
            .overlay(Circle().strokeBorder(lesson.id == course.nextLessonId ? Theme.indigo.opacity(0.25) : .clear, lineWidth: 4).padding(-5))
            VStack(alignment: .leading, spacing: 3) {
                Text(lesson.title).font(.headlineRounded).foregroundStyle(lesson.isLocked ? Theme.inkSecondary : Theme.ink)
                Label("\(lesson.kindTitle) · \(lesson.minutes) min", systemImage: lesson.symbol)
                    .font(.caption).foregroundStyle(Theme.inkSecondary)
            }
            Spacer(minLength: 0)
            if !lesson.isLocked { Image(systemName: "chevron.right").font(.caption.weight(.bold)).foregroundStyle(Theme.inkSecondary) }
        }
        .multilineTextAlignment(.leading)
        .padding(.vertical, 10)
        .accessibilityElement(children: .combine)
        .accessibilityLabel("\(lesson.title), \(lesson.isCompleted ? "completed" : lesson.isLocked ? "locked" : lesson.id == course.nextLessonId ? "suggested next step" : "available")")
    }
}

private struct LearningLessonView: View {
    @Environment(AppModel.self) private var app
    @Environment(\.dismiss) private var dismiss
    @Bindable var model: LearningCourseModel
    let lessonId: String
    @State private var answers: [String: String] = [:]
    @State private var message: String?
    @State private var error: String?
    @State private var saving = false
    @State private var completedNow = false
    @State private var showPractice = false

    private var lesson: LearningLesson? { model.course?.lessons.first { $0.id == lessonId } }

    var body: some View {
        ScrollView {
            if let lesson {
                VStack(alignment: .leading, spacing: 20) {
                    Label("\(lesson.kindTitle) · \(lesson.minutes) min", systemImage: lesson.symbol)
                        .font(.footnote.weight(.semibold)).foregroundStyle(Theme.indigo)
                    Text(lesson.title).font(.display).foregroundStyle(Theme.ink)
                    Text(lesson.teaching).font(.body).foregroundStyle(Theme.inkSecondary)
                    if lesson.id.hasPrefix("shape.") { StoryScaffoldView() }
                    if let example = lesson.example, !example.isEmpty {
                        VStack(alignment: .leading, spacing: 8) {
                            Eyebrow("AN EXAMPLE", color: Theme.indigo)
                            Text(example).font(.subheadline).foregroundStyle(Theme.ink)
                        }.card()
                    }
                    if let question = lesson.question {
                        Text(question).font(.headlineRounded).foregroundStyle(Theme.ink)
                        ForEach(lesson.choices) { choice in
                            Button {
                                answers["choice"] = choice.id
                                message = nil
                                completedNow = false
                            } label: {
                                HStack(alignment: .top, spacing: 10) {
                                    Image(systemName: answers["choice"] == choice.id ? "checkmark.circle.fill" : "circle")
                                    Text(choice.text).frame(maxWidth: .infinity, alignment: .leading)
                                }
                                .foregroundStyle(answers["choice"] == choice.id ? Theme.indigo : Theme.ink)
                                .padding(16)
                                .background(answers["choice"] == choice.id ? Theme.indigo.opacity(0.09) : Theme.surface, in: RoundedRectangle(cornerRadius: 16))
                                .overlay(RoundedRectangle(cornerRadius: 16).stroke(answers["choice"] == choice.id ? Theme.indigo : Theme.stroke))
                                .multilineTextAlignment(.leading)
                            }.buttonStyle(.plain)
                        }
                    }
                    if lesson.kind == "speak" || lesson.id == "shape.build" || lesson.id == "land.build" {
                        previousNotes
                    }
                    ForEach(lesson.fields) { field in
                        VStack(alignment: .leading, spacing: 6) {
                            Text(field.label).font(.headlineRounded)
                            Text(field.hint).font(.caption).foregroundStyle(Theme.inkSecondary)
                            TextField(field.hint, text: Binding(
                                get: { answers[field.id] ?? "" },
                                set: { answers[field.id] = String($0.prefix(2000)); completedNow = false }), axis: .vertical)
                                .lineLimit(3...8).padding(14).background(Theme.surface, in: RoundedRectangle(cornerRadius: 14))
                                .accessibilityLabel(field.label)
                        }
                    }
                    if lesson.kind == "speak" {
                        if lesson.practiceLocked {
                            Text("Upgrade to Pro to continue speaking practice. Your lesson notes stay saved.")
                                .font(.footnote).foregroundStyle(Theme.inkSecondary)
                            Button("See Pro") { app.present(.paywall) }.buttonStyle(.secondaryPill)
                        } else {
                            Button { showPractice = true } label: {
                                Label("Practice with Alex", systemImage: "waveform")
                            }.buttonStyle(.primaryPill)
                            Text("You'll hear a question, answer, then respond to a follow-up. Review the feedback and try again if you like.")
                                .font(.footnote).foregroundStyle(Theme.inkSecondary)
                        }
                    }
                    if let error { Text(error).foregroundStyle(Theme.danger).font(.subheadline) }
                    if let message {
                        Label(message, systemImage: completedNow ? "checkmark.circle.fill" : "lightbulb")
                            .foregroundStyle(completedNow ? Theme.mint : Theme.indigo).font(.subheadline).card()
                    }
                    if !lesson.fields.isEmpty {
                        Button("Save draft for later") { Task { await submit(draft: true) } }
                            .disabled(saving).font(.subheadline.weight(.semibold))
                    }
                }.padding(Theme.gutter)
            }
        }
        .scrollDismissesKeyboard(.interactively)
        .screenBackground()
        .navigationBarTitleDisplayMode(.inline)
        .safeAreaInset(edge: .bottom) {
            if let lesson {
                Button {
                    if completedNow { dismiss() }
                    else { Task { await submit(draft: false) } }
                } label: {
                    Text(completedNow ? "Back to my path" : (lesson.kind == "check" ? "Check answer" : "Complete step"))
                }
                .buttonStyle(.primaryPill)
                .disabled(saving || lesson.isLocked || (lesson.kind == "check" && answers["choice"] == nil)
                          || (lesson.kind == "speak" && lesson.practiceLocked && !lesson.isCompleted))
                .padding(Theme.gutter).background(Theme.background)
            }
        }
        .task(id: "\(model.course?.selectedContext ?? "")-\(lessonId)") { answers = lesson?.savedAnswers ?? [:] }
        .sheet(isPresented: $showPractice, onDismiss: { Task { await model.load(app) } }) {
            if let missionId = lesson?.missionId {
                NavigationStack {
                    MissionView(missionId: missionId)
                        .toolbar { ToolbarItem(placement: .topBarTrailing) { Button("Back to lesson") { showPractice = false } } }
                }
            }
        }
    }

    private var previousNotes: some View {
        let notes = model.course?.lessons.filter { $0.kind == "write" && !$0.savedAnswers.isEmpty } ?? []
        return Group {
            if !notes.isEmpty {
                DisclosureGroup("Your story notes") {
                    VStack(alignment: .leading, spacing: 12) {
                        ForEach(notes) { note in
                            ForEach(note.fields) { field in
                                if let value = note.savedAnswers[field.id], !value.isEmpty {
                                    Text("\(field.label): \(value)").font(.subheadline).foregroundStyle(Theme.inkSecondary)
                                }
                            }
                        }
                    }.padding(.top, 10)
                }.card()
            }
        }
    }

    private func submit(draft: Bool) async {
        guard !saving, let course = model.course else { return }
        saving = true
        error = nil
        defer { saving = false }
        do {
            let result = try await app.api.submitLearningLesson(courseId: course.id, lessonId: lessonId,
                                                               body: LearningSubmission(context: course.selectedContext, answers: answers), draft: draft)
            model.course = result.course
            message = result.message
            completedNow = result.accepted && !draft
            if completedNow { Haptics.success(); await app.refreshProgress() }
        } catch { self.error = error.userMessage }
    }
}

/// A teaching illustration, not a computed graph of the learner's delivery or an intensity score.
private struct StoryScaffoldView: View {
    @State private var selected = 0
    private let names = ["Before", "Disruption", "Actions", "Turning point", "After"]
    private let hints = ["What was normal?", "What changed?", "What did you do because of it?", "What shifted the outcome?", "What is different now?"]
    private let positions: [CGPoint] = [.init(x: 0.06, y: 0.78), .init(x: 0.28, y: 0.78), .init(x: 0.48, y: 0.43), .init(x: 0.68, y: 0.12), .init(x: 0.94, y: 0.64)]

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("Your story scaffold").font(.headlineRounded)
            GeometryReader { geometry in
                Path { path in
                    for (i, point) in positions.enumerated() {
                        let p = CGPoint(x: point.x * geometry.size.width, y: point.y * geometry.size.height)
                        if i == 0 { path.move(to: p) } else { path.addLine(to: p) }
                    }
                }.stroke(Theme.indigo.opacity(0.5), style: StrokeStyle(lineWidth: 3, lineCap: .round, lineJoin: .round))
                ForEach(positions.indices, id: \.self) { i in
                    Button { selected = i } label: {
                        Text("\(i + 1)").font(.caption.weight(.bold)).foregroundStyle(.white)
                            .frame(width: 30, height: 30).background(selected == i ? Theme.mint : Theme.indigo, in: Circle())
                            .frame(width: 44, height: 44)
                    }
                    .position(x: positions[i].x * geometry.size.width, y: positions[i].y * geometry.size.height)
                    .accessibilityLabel(names[i] + ". " + hints[i])
                }
            }.frame(height: 110)
            Text("\(names[selected]): \(hints[selected])").font(.subheadline).foregroundStyle(Theme.ink)
            Text("Tap a beat. The shape is a guide to structure, not a required emotional arc.")
                .font(.caption).foregroundStyle(Theme.inkSecondary)
        }.card(background: Theme.indigo.opacity(0.06))
    }
}
