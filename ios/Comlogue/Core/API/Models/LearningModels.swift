import Foundation

struct LearningContext: Codable, Hashable, Sendable, Identifiable {
    let id: String
    let title: String
}

struct LearningField: Codable, Hashable, Sendable, Identifiable {
    let id: String
    let label: String
    let hint: String
    let example: String?
}

struct LearningChoice: Codable, Hashable, Sendable, Identifiable {
    let id: String
    let text: String
}

struct LearningLesson: Codable, Hashable, Sendable, Identifiable {
    let id: String
    let title: String
    let kind: String
    let minutes: Int
    let teaching: String
    let question: String?
    let choices: [LearningChoice]
    let fields: [LearningField]
    let example: String?
    let missionId: String?
    let practiceLocked: Bool
    let status: String
    let savedAnswers: [String: String]

    var isCompleted: Bool { status == "completed" }
    var isLocked: Bool { status == "locked" }
    var kindTitle: String {
        switch kind {
        case "check": return "Learn & discover"
        case "write": return "Build your story"
        case "speak": return "Say it out loud"
        default: return "Try it in your life"
        }
    }
    var symbol: String {
        switch kind {
        case "check": return "lightbulb.fill"
        case "write": return "pencil.line"
        case "speak": return "waveform"
        default: return "figure.walk"
        }
    }
}

struct LearningUnit: Codable, Hashable, Sendable, Identifiable {
    let id: String
    let title: String
    let subtitle: String
    let dimension: String
    let lessons: [LearningLesson]
}

struct LearningCourseSummary: Codable, Hashable, Sendable, Identifiable {
    let id: String
    let title: String
    let subtitle: String
    let symbol: String
    let contexts: [LearningContext]
    let selectedContext: String
    let recommended: Bool
    let recommendation: String
    let completedLessons: Int
    let totalLessons: Int
    let nextLessonId: String?
}

struct LearningCatalog: Codable, Sendable { let courses: [LearningCourseSummary] }

struct LearningCourse: Codable, Sendable, Identifiable {
    let id: String
    let title: String
    let subtitle: String
    let symbol: String
    let contexts: [LearningContext]
    let selectedContext: String
    let recommended: Bool
    let recommendation: String
    let completedLessons: Int
    let totalLessons: Int
    let nextLessonId: String?
    let description: String
    let progressNote: String
    let units: [LearningUnit]
    let returnPractice: [LearningPractice]

    var lessons: [LearningLesson] { units.flatMap(\.lessons) }
    var nextLesson: LearningLesson? { lessons.first { $0.id == nextLessonId } }
    var completionFraction: Double { totalLessons > 0 ? Double(completedLessons) / Double(totalLessons) : 0 }
}

struct LearningContextRequest: Codable, Sendable { let context: String }
struct LearningSubmission: Codable, Sendable {
    let context: String
    let answers: [String: String]
}
struct LearningResult: Codable, Sendable {
    let accepted: Bool
    let message: String
    let course: LearningCourse
}

struct LearningDictation: Codable, Sendable {
    let text: String
    let needsReview: Bool
}

struct LearningPractice: Codable, Sendable, Identifiable {
    let courseId: String
    let context: String
    let unitId: String
    let title: String
    let missionId: String
    let sourceAttemptId: String?
    let focus: String
    let prompt: String
    let completedConversations: Int
    let dueAt: Date?
    let isDue: Bool
    let previousReflection: [String: String]?
    var id: String { "\(courseId).\(context).\(unitId)" }
}

struct LearningPracticeSubmission: Codable, Sendable {
    let context: String
    let answers: [String: String]
    let requestId: String
    let sourceAttemptId: String?
}
