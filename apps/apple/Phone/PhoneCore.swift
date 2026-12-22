import CoreVideo
import Foundation

/// Stands where the engine helper stands on a Mac, and does everything except checking poses.
/// The files have the same form as the computer's, so a later version can share code with it.
public final class EngineClient {
    public var onMessage: ((String, Data) -> Void)?
    public var onExit: (() -> Void)?

    private let all: [String: Any]
    private let programmes: [[String: Any]]
    private let folder: URL
    private var chosen = ""
    private var done = Set<Int>()
    private var progress: URL { folder.appendingPathComponent("programme_progress.json") }
    private var log: URL { folder.appendingPathComponent("practice_log.jsonl") }

    public init(app: String) {
        let data = Bundle.main.url(forResource: "library", withExtension: "json").flatMap { try? Data(contentsOf: $0) } ?? Data()
        all = (try? JSONSerialization.jsonObject(with: data) as? [String: Any]) ?? [:]
        programmes = all["programmes"] as? [[String: Any]] ?? []
        folder = URL.applicationSupportDirectory
    }

    public func start() throws {
        guard let first = programmes.first?["id"] as? String else { throw CocoaError(.fileReadCorruptFile) }
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        var here = folder, values = URLResourceValues()
        values.isExcludedFromBackup = true      // practice history stays on this phone
        try here.setResourceValues(values)
        chosen = first
        guard let data = try? Data(contentsOf: progress), let saved = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
              let id = saved["programme_id"] as? String, programmes.contains(where: { $0["id"] as? String == id }) else { return }
        chosen = id
        done = Set((saved["completed_days"] as? [Int] ?? []).filter { $0 >= 0 })
    }

    public func send(_ command: String, _ fields: [String: Any] = [:]) {
        switch command {
        case "library": library()
        case "programme":
            if let id = fields["id"] as? String, id != chosen || fields["again"] as? Bool == true { chosen = id; done = []; save() }
            library()
        case "day_done": if let day = fields["day"] as? Int { done.insert(day); save() }
        case "timed": if let id = fields["id"] as? String, let seconds = fields["seconds"] as? Double { timed(id, seconds) }
        case "history": answer("history", ["rows": rows().suffix(200).map { $0 }])
        default: break
        }
    }

    private func answer(_ type: String, _ fields: [String: Any]) {
        if let data = try? JSONSerialization.data(withJSONObject: fields) { onMessage?(type, data) }
    }

    private func library() {
        guard let programme = programmes.first(where: { $0["id"] as? String == chosen }) else { return }
        let count = (programme["days"] as? [Any])?.count ?? 0
        answer("library", ["programme": programme, "programmes": programmes, "poses": all["poses"] ?? [:], "completed": done.sorted(), "today": (0..<count).first { !done.contains($0) } ?? NSNull()])
    }

    private func save() {
        if let data = try? JSONSerialization.data(withJSONObject: ["programme_id": chosen, "completed_days": done.sorted()]) { try? data.write(to: progress, options: .atomic) }
    }

    private func rows() -> [Any] {
        ((try? String(contentsOf: log, encoding: .utf8)) ?? "").split(separator: "\n").compactMap { try? JSONSerialization.jsonObject(with: Data($0.utf8)) }
    }

    private func timed(_ id: String, _ seconds: Double) {
        guard let pose = (all["poses"] as? [String: [String: Any]])?[id] else { return }
        let writer = ISO8601DateFormatter(); writer.formatOptions = [.withInternetDateTime, .withFractionalSeconds]
        let ended = Date(), end = writer.string(from: ended)
        let row: [String: Any] = ["timestamp": end, "pose_id": id, "display_name": pose["name"] ?? id, "held_seconds": 0.0, "target_seconds": pose["hold"] ?? 0.0, "completed": false,
                                  "started_at": writer.string(from: ended.addingTimeInterval(-seconds)), "ended_at": end, "mode": "timer"]
        guard let line = try? JSONSerialization.data(withJSONObject: row) else { return }
        if let file = try? FileHandle(forWritingTo: log) {
            defer { try? file.close() }
            _ = try? file.seekToEnd()
            try? file.write(contentsOf: line + Data([10]))
        } else { try? (line + Data([10])).write(to: log) }
    }

    public func send(frame: CVPixelBuffer) {}
    public func reportLostCamera() {}
    public func closeAndWait() {}
}

/// Phones do not open the camera yet. This keeps the shared practice model the same on both.
public final class CameraFeed {
    public enum Access { case allowed, undecided, denied }
    public var onFrame: ((CVPixelBuffer) -> Void)?
    public var onConnectionChange: (() -> Void)?
    public let lastFrame = Date.distantPast, aspect = 16.0 / 9, access = Access.denied, hasCamera = false
    public init(framesPerSecond: Double) {}
    public func requestAccess() async -> Bool { false }
    public func start() -> Bool { false }
    public func stop() {}
}
