import Core
import Foundation
import UserNotifications

/// The wording of the first questions, shared by every platform (apps/design/onboarding.json).
struct Questions: Decodable {
    struct Option: Decodable { var id: String; var title: String; var text: String?; var week: String?; var came: String?; var pace: Double?; var minutes: Int? }
    struct Page: Decodable { var title: String; var text: String?; var button: String?; var options: [Option]?; var refused: String?; var name: String?; var email: String?; var wrong: String?; var care: String? }
    struct Choice: Decodable { var title: String; var options: [String] }
    struct About: Decodable { var title: String; var text: String; var age: Choice; var gender: Choice }
    var welcome: Page, goal: Page, experience: Page, about: About, reminder: Page, sign: Page, plan: Page

    static let all: Questions = {
        let file = Bundle.main.url(forResource: "onboarding", withExtension: "json")!
        // The shared wording spells the name out.
        let text = try! String(contentsOf: file, encoding: .utf8).replacingOccurrences(of: "Sunfold", with: AppInfo.sunfold)
        return try! JSONDecoder().decode(Questions.self, from: Data(text.utf8))
    }()
}

/// What the person told us. It is kept on this device; nothing sends it anywhere.
struct Profile: Codable, Equatable {
    var name = "", email = ""
    var goal: String?, experience: String?, age: String?, gender: String?
    /// Minutes after midnight, or nil for no reminder.
    var reminder: Int?

    var week: String? { option(Questions.all.goal, goal)?.week }
    var came: String? { option(Questions.all.goal, goal)?.came }
    var pace: Double { option(Questions.all.experience, experience)?.pace ?? 1 }
    /// Children are not asked for an email.
    var mayGiveEmail: Bool { age != Questions.all.about.age.options[0] }
    var emailLooksRight: Bool { email.isEmpty || email.range(of: #"^[^@\s]+@[^@\s]+\.[^@\s]+$"#, options: .regularExpression) != nil }
    private func option(_ page: Questions.Page, _ id: String?) -> Questions.Option? { page.options?.first { $0.id == id } }

    private static var file: URL {
        let base = ProcessInfo.processInfo.environment["DATA_FOLDER"].map { URL(fileURLWithPath: $0) } ?? URL.applicationSupportDirectory
        return base.appendingPathComponent("Sunfold/profile.json")
    }
    static func load() -> Profile? { (try? Data(contentsOf: file)).flatMap { try? JSONDecoder().decode(Profile.self, from: $0) } }
    func save() {
        try? FileManager.default.createDirectory(at: Self.file.deletingLastPathComponent(), withIntermediateDirectories: true)
        try? JSONEncoder().encode(self).write(to: Self.file, options: .atomic)
        // "Kept on this device" also means not in a cloud backup. Every save makes a new file, so it is marked every time.
        var file = Self.file; var values = URLResourceValues(); values.isExcludedFromBackup = true
        try? file.setResourceValues(values)
    }
    static func delete() { try? FileManager.default.removeItem(at: file) }
}

func clock(_ minutes: Int) -> String {
    Calendar.current.date(bySettingHour: minutes / 60, minute: minutes % 60, second: 0, of: .now)!.formatted(date: .omitted, time: .shortened)
}

/// One notification a day, shown by the system even when the app is closed.
enum Reminder {
    /// Asks for permission when needed. Returns false when the person or the system refuses.
    static func set(_ minutes: Int?, name: String) async -> Bool {
        let centre = UNUserNotificationCenter.current()
        centre.removePendingNotificationRequests(withIdentifiers: ["daily"])
        guard let minutes else { return true }
        guard (try? await centre.requestAuthorization(options: [.alert, .sound])) == true else { return false }
        let content = UNMutableNotificationContent()
        content.title = name.isEmpty ? "Time to practise" : "Time to practise, \(name)"
        content.body = "Your next day is waiting. A few minutes is enough."
        content.sound = .default
        let when = UNCalendarNotificationTrigger(dateMatching: DateComponents(hour: minutes / 60, minute: minutes % 60), repeats: true)
        return (try? await centre.add(UNNotificationRequest(identifier: "daily", content: content, trigger: when))) != nil
    }
}

extension Model {
    /// "Good evening, Maya"
    var greeting: String {
        let hour = Calendar.current.component(.hour, from: .now), part = hour < 5 ? "Good evening" : hour < 12 ? "Good morning" : hour < 18 ? "Good afternoon" : "Good evening"
        return profile.map { $0.name.isEmpty ? part : "\(part), \($0.name)" } ?? part
    }

    /// The week, the holds and the reminder, in plain sentences.
    func planned(_ profile: Profile) -> String {
        guard let library else { return "" }
        let week = library.programmes.first { $0.id == profile.week } ?? library.programmes[0]
        var out = library.completed.isEmpty ? "\(week.title). \(week.blurb)" : "You carry on with \(library.programme.title), where you left off."
        if profile.pace < 1 { out += " Your holds start shorter. You can lengthen them in your profile." }
        if let at = profile.reminder { out += " \(AppInfo.sunfold) will remind you at \(clock(at))." }
        return out
    }
}
