import CryptoKit
import Foundation
import Observation

/// The rules in docs/design/trial-and-activation.md.
public enum License {
    public enum State: Equatable, Sendable { case trial(days: Int), ended, active }

    public static func state(now: Double, first: Double, last: Double, key: String?, app: String) -> State {
        if let key, accepts(key, among: AppInfo.keys[app] ?? [], app: app) { return .active }
        let left = first + Double(AppInfo.trialDays) * 86400 - max(now, last)
        return left > 0 ? .trial(days: Int(min((left / 86400).rounded(.up), Double(AppInfo.trialDays)))) : .ended
    }

    public static func clean(_ typed: String) -> String {
        String(typed.uppercased().compactMap { c -> Character? in
            c == "O" ? "0" : c == "I" || c == "L" ? "1" : c.isASCII && (c.isLetter || c.isNumber) ? c : nil
        })
    }

    /// Five groups of five, with no dash at the end so that deleting is never stuck on one.
    public static func grouped(_ typed: String) -> String {
        let key = Array(clean(typed).prefix(25))
        return stride(from: 0, to: key.count, by: 5).map { String(key[$0..<min($0 + 5, key.count)]) }.joined(separator: "-")
    }

    static func fingerprint(_ key: String, app: String) -> String {
        SHA256.hash(data: Data("\(app):\(key)".utf8)).map { String(format: "%02x", $0) }.joined()
    }

    static func accepts(_ typed: String, among keys: Set<String>, app: String) -> Bool {
        let key = clean(typed)
        return key.count == 25 && keys.contains(fingerprint(key, app: app))
    }
}

private struct Record: Codable {
    var first: Double, last: Double, key: String?
    func encode(to encoder: Encoder) throws {
        var values = encoder.container(keyedBy: CodingKeys.self)
        try values.encode(first, forKey: .first)
        try values.encode(last, forKey: .last)
        try values.encode(key, forKey: .key)     // written as null, not left out
    }
}

/// One app's trial and key, kept in license.json and in the settings store.
@MainActor @Observable
public final class LicenseStore {
    public private(set) var state = License.State.ended
    public var asking = false      // the activation sheet

    @ObservationIgnored private let app: String
    @ObservationIgnored private let file: URL?
    @ObservationIgnored private let defaults: UserDefaults?
    @ObservationIgnored private let keys: Set<String>
    @ObservationIgnored private let clock: () -> Double
    @ObservationIgnored private var record: Record
    @ObservationIgnored private var saved = 0.0
    @ObservationIgnored private var timer: Timer?

    /// `app` is "keel" or "sunfold". With DATA_FOLDER set, only the file there is used.
    public convenience init(app: String) {
        let folder = ProcessInfo.processInfo.environment["DATA_FOLDER"]
        let base = folder.map { URL(fileURLWithPath: $0) } ?? URL.applicationSupportDirectory
        self.init(app: app, file: base.appendingPathComponent("\(app.capitalized)/license.json"), defaults: folder == nil ? .standard : nil)
    }

    init(app: String, file: URL?, defaults: UserDefaults?, keys: Set<String>? = nil, clock: @escaping () -> Double = { Date().timeIntervalSince1970 }) {
        self.app = app; self.file = file; self.defaults = defaults; self.clock = clock
        let keys = keys ?? AppInfo.keys[app] ?? []
        self.keys = keys
        let copies = [file.flatMap { try? Data(contentsOf: $0) }, defaults?.string(forKey: "license").map { Data($0.utf8) }]
            .compactMap { $0.flatMap { try? JSONDecoder().decode(Record.self, from: $0) } }
        let now = clock()
        // A key this build does not know is still kept, for the build that does.
        let found = copies.compactMap(\.key)
        record = Record(first: copies.map(\.first).min() ?? now, last: max(now, copies.map(\.last).max() ?? now),
                        key: found.first { License.accepts($0, among: keys, app: app) } ?? found.first)
        save()
        refresh()
        // The app can stay open for days.
        timer = Timer.scheduledTimer(withTimeInterval: 60, repeats: true) { [weak self] _ in MainActor.assumeIsolated { self?.refresh() } }
    }

    public func refresh() {
        let time = max(clock(), record.last)
        record.last = time
        if time - saved >= 3600 { save() }
        let known = record.key.map { License.accepts($0, among: keys, app: app) } ?? false
        let fresh = known ? .active : License.state(now: time, first: record.first, last: record.last, key: nil, app: app)
        // Saved at once, or setting the clock back would bring the last hour of the trial back.
        if fresh != state { state = fresh; if fresh == .ended { save() } }
    }

    /// Asked before anything new starts. When the trial is over the activation sheet opens instead.
    public func allows() -> Bool {
        refresh()
        if state == .ended { asking = true }
        return state != .ended
    }

    public func activate(_ typed: String) -> Bool {
        guard License.accepts(typed, among: keys, app: app) else { return false }
        record.key = License.clean(typed)
        save()
        state = .active
        return true
    }

    private func save() {
        saved = record.last
        guard let data = try? JSONEncoder().encode(record) else { return }
        defaults?.set(String(decoding: data, as: UTF8.self), forKey: "license")
        guard let file else { return }
        try? FileManager.default.createDirectory(at: file.deletingLastPathComponent(), withIntermediateDirectories: true)
        try? data.write(to: file, options: .atomic)
    }

    // MARK: Words

    public var name: String { app == "keel" ? AppInfo.keel : AppInfo.sunfold }

    public var line: String {
        switch state {
        case .trial(1): "Last day of your trial"
        case .trial(let days): "\(days) days left in your trial"
        case .ended: "Your trial has ended"
        case .active: "Activated, key ending \(record.key?.suffix(5) ?? "")"
        }
    }

    public var endedText: String { "Your \(AppInfo.trialDays)-day trial has ended. Enter the key you were given to keep using \(name). Your history is still here." }
}
