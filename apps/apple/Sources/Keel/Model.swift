import AppKit
import Core
import Observation
import UserNotifications

struct Check: Decodable {
    var status: String
    var unavailableReason: String?
    var measuredValue: Double?
    var threshold: Double
    var displayAngleDeg: Double?
    var past: Bool { status == "drifting" || status == "reminded" }
    /// Where the raw reading sits against its limit. Both use the engine's own units, which are not the degrees on screen.
    var share: Double { (measuredValue ?? 0) / threshold }
}

struct Segment: Decodable { var check: String; var state: String; var start: Double; var end: Double }

struct Session: Decodable {
    var start: Double?
    var end: Double?
    var tracked = 0.0
    var untracked = 0.0
    var reminders: [String: Int] = [:]
    var longest = 0.0
    var segments: [Segment] = []
    var reminderCount: Int { reminders.values.reduce(0, +) }
}

struct PastSession: Decodable, Identifiable {
    var sessionId: String
    var start: Double?
    var end: Double?
    var trackedSeconds: Double
    var reminders: Int
    var segments: [Segment]
    var id: String { sessionId }
}

/// One week, counted by the engine helper, with the finished page for saving.
struct WeekReport: Decodable, Identifiable {
    struct Day: Decodable, Identifiable { var day: String; var tracked: Double; var past: Double; var id: String { day } }
    struct PartTotal: Decodable, Identifiable { var check: String; var past: Double; var reminders: Int; var id: String { check } }
    var start: String, end: String
    var days: [Day], parts: [PartTotal]
    var tracked: Double, past: Double, longest: Double
    var level: Double?
    var reminders: Int
    var summary: String, tip: String?
    var page: String
    var id: String { start }
}

private struct StateMessage: Decodable {
    var engineState: String
    var tracking: String
    var calibrationProgress: Double?
    var checks: [String: Check]
    var failure: String?
    var session: Session
}

enum Part: String, CaseIterable, Identifiable {
    case shoulders = "shoulder_tilt", head = "lateral_head_tilt", height = "slouch", trunk = "trunk_lean"
    var id: String { rawValue }
    var name: String { switch self { case .shoulders: "Shoulders"; case .head: "Head"; case .height: "Height"; case .trunk: "Trunk" } }
    var unit: String { switch self { case .height: "against the height you taught \(AppInfo.keel)"; case .head: "tilt"; default: "from even" } }
    var word: String { switch self { case .shoulders, .trunk: "Leaning"; case .head: "Tilted"; case .height: "Low" } }
    var advice: String {
        switch self {
        case .shoulders: "One shoulder has dropped. Let them both settle."
        case .head: "Your head is tipped to one side. Let it float back up."
        case .height: "You have sunk below your usual height. Grow a little taller."
        case .trunk: "You are leaning to one side. Find the middle of your chair."
        }
    }
    func reading(_ check: Check) -> String? {
        // The engine's height figure is in points of shoulder width, which means nothing to a reader.
        if self == .height { return check.measuredValue == nil ? nil : check.past ? "Low" : "Usual" }
        return check.displayAngleDeg.map { String(format: "%.1f°", abs($0)) }
    }
}

@MainActor @Observable
final class Model {
    enum Phase: Equatable { case welcome, denied, noCamera, starting, calibrating, calibrationFailed, watching, paused, ended, engineStopped }

    private(set) var phase = Phase.welcome
    private(set) var progress = 0.0
    private(set) var failure = ""
    private(set) var tracking = "ok"
    private(set) var checks: [String: Check] = [:]
    private(set) var session = Session()
    private(set) var history: [PastSession] = []
    private(set) var reports: [WeekReport] = []
    /// Smoothed signed angles for drawing. Positive: the person's own right side is lower, which is the right of a mirror image.
    private(set) var lean = 0.0
    private(set) var headLean = 0.0
    private(set) var flagged: Part?
    private(set) var reminded: Part?
    var tab = Tab.now
    var remindersOn = UserDefaults.standard.bool(forKey: "notify") { didSet { UserDefaults.standard.set(remindersOn, forKey: "notify") } }
    var widgetOn = UserDefaults.standard.object(forKey: "widget") as? Bool ?? true { didSet { UserDefaults.standard.set(widgetOn, forKey: "widget"); onWidgetChange?() } }
    /// Put away until the main window has been open again, or until it is chosen in the menu bar. Not kept.
    var widgetAway = false { didSet { onWidgetChange?() } }
    var widgetWanted: Bool {
        get { widgetOn && !widgetAway }
        set { widgetAway = false; widgetOn = newValue }
    }
    /// Percent. How small a lean counts; the engine turns it into limits.
    var sensitivity = UserDefaults.standard.object(forKey: "sensitivity") as? Int ?? 30 {
        didSet { if sensitivity != oldValue { UserDefaults.standard.set(sensitivity, forKey: "sensitivity"); engine?.send("sensitivity", ["percent": sensitivity]) } }
    }
    @ObservationIgnored var onWidgetChange: (() -> Void)?
    enum Tab: String, CaseIterable { case now = "Now", history = "History", report = "Report", setup = "Settings" }

    let license = LicenseStore(app: "keel")
    @ObservationIgnored let camera = CameraFeed(framesPerSecond: 10)
    @ObservationIgnored private var engine: EngineClient?
    @ObservationIgnored private var opening: String?      // command to send once the first frame arrives
    @ObservationIgnored private var wanted = "start"    // the command the camera was last turned on for
    @ObservationIgnored private var candidate: (part: Part?, since: Date)?
    @ObservationIgnored private var finished = false    // the engine has saved its session and cannot start another
    @ObservationIgnored private var watchdog: Timer?
    private(set) var engineReady = false
    @ObservationIgnored private var refreshed = Date.distantPast

    var isLive: Bool { phase == .watching && tracking == "ok" }
    var cameraOn: Bool { [.starting, .calibrating, .watching].contains(phase) }
    var canPause: Bool { [.calibrating, .watching, .paused].contains(phase) }

    init() {
        camera.onFrame = { [weak self] frame in self?.forward(frame) }
        camera.onConnectionChange = { [weak self] in Task { @MainActor in self?.cameraChanged() } }
        let center = NSWorkspace.shared.notificationCenter
        center.addObserver(forName: NSWorkspace.willSleepNotification, object: nil, queue: .main) { [weak self] _ in
            MainActor.assumeIsolated { if let self, [.calibrating, .watching].contains(self.phase) { self.togglePause() } }     // stays paused: the camera never comes back on by itself
        }
        watchdog = Timer.scheduledTimer(withTimeInterval: 0.5, repeats: true) { [weak self] _ in
            MainActor.assumeIsolated {
                guard let self, [.calibrating, .watching].contains(self.phase), Date().timeIntervalSince(self.camera.lastFrame) > 2 else { return }
                self.engine?.reportLostCamera()
            }
        }
        openEngine()
        askHistory()
    }

    // MARK: Actions

    func begin() async {
        // "Try again" in a session that is already running carries on with it, trial over or not.
        if phase == .noCamera, wanted != "start" { startCamera(then: wanted); return }
        if phase == .calibrationFailed, session.start != nil { startCamera(then: "recalibrate"); return }
        guard license.allows() else { return }
        if camera.access == .undecided, await !camera.requestAccess() { phase = .denied; return }
        guard camera.access == .allowed else { phase = .denied; return }
        if phase == .ended { engine?.close(); engine = nil }    // still saving the last session, and cannot start again
        if engine == nil { openEngine(); askHistory() }
        guard engine != nil else { return }
        session = Session(); checks = [:]; flagged = nil; reminded = nil
        startCamera(then: "start")
    }

    func recalibrate() {
        tab = .now
        if phase == .paused { startCamera(then: "recalibrate") } else if phase == .watching { phase = .calibrating; progress = 0; engine?.send("recalibrate") } else { Task { await begin() } }
    }

    func togglePause() {
        if phase == .paused {
            startCamera(then: "resume")
        } else if canPause {
            phase = .paused
            settle()
            engine?.send("pause")
            camera.stop()
        }
    }

    func end() {
        phase = .ended
        settle()
        camera.stop()
        engine?.send("stop")
    }

    /// Sessions and weeks again, since the sensitivity decides which leans they show.
    func askHistory() {
        if engine == nil, phase == .ended { openEngine() }
        engine?.send("history", ["name": AppInfo.keel])
    }

    func quit() { camera.stop(); engine?.closeAndWait() }

    func setReminders(_ on: Bool) async {
        guard on else { remindersOn = false; return }
        remindersOn = (try? await UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound])) ?? false
    }

    // MARK: Engine and camera

    private func openEngine() {
        let client = EngineClient(app: "keel")
        client.onMessage = { [weak self] type, data in MainActor.assumeIsolated { self?.receive(type, data) } }
        client.onExit = { [weak self] in MainActor.assumeIsolated { self?.engineLeft() } }
        engineReady = false
        finished = false
        do { try client.start(); engine = client; client.send("sensitivity", ["percent": sensitivity]) } catch { engine = nil; phase = .engineStopped }
    }

    private func engineLeft() {
        camera.stop()
        engine = nil
        settle()
        phase = .engineStopped
    }

    private func startCamera(then command: String) {
        opening = command
        wanted = command
        progress = 0
        phase = .starting
        if !camera.start() { opening = nil; phase = .noCamera }
    }

    private func cameraChanged() {
        if phase == .noCamera, camera.hasCamera { phase = wanted == "start" ? .welcome : wanted == "resume" ? .paused : .calibrationFailed }
        else if cameraOn, camera.hasCamera { _ = camera.start() }
    }

    nonisolated private func forward(_ buffer: CVPixelBuffer) {
        nonisolated(unsafe) let frame = buffer
        DispatchQueue.main.async {
            MainActor.assumeIsolated {
                if let command = self.opening {
                    self.opening = nil
                    self.engine?.send(command)
                    self.phase = command == "resume" ? .watching : .calibrating
                }
                if [.calibrating, .watching].contains(self.phase) { self.engine?.send(frame: frame) }
            }
        }
    }

    private func receive(_ type: String, _ data: Data) {
        let decoder = JSONDecoder.engine
        switch type {
        case "ready": engineReady = true
        case "state":
            if let message = try? decoder.decode(StateMessage.self, from: data) { apply(message) }
        case "reminder":
            struct Reminder: Decodable { var check: String }
            if let part = (try? decoder.decode(Reminder.self, from: data)).flatMap({ Part(rawValue: $0.check) }) { remind(part) }
        case "summary":
            struct Summary: Decodable { var session: Session }
            if let summary = try? decoder.decode(Summary.self, from: data) { session = summary.session }
            finished = true
            askHistory()
        case "history":
            struct History: Decodable { var rows: [PastSession]; var reports: [WeekReport] }
            if let fresh = try? decoder.decode(History.self, from: data) { history = fresh.rows.reversed(); reports = fresh.reports }
            if finished { engine?.close(); engine = nil; finished = false }
        default: break
        }
    }

    private func apply(_ message: StateMessage) {
        guard phase == .calibrating || phase == .watching else { session = message.session; return }   // a late answer after pausing
        let fresh = message.checks
        // Numbers people read change twice a second; anything that changes meaning shows at once.
        if tracking != message.tracking || fresh.mapValues(\.status) != checks.mapValues(\.status) || Date().timeIntervalSince(refreshed) > 0.5 {
            refreshed = Date()
            session = message.session
            checks = fresh
            if tracking != message.tracking { tracking = message.tracking }
        }
        if let value = message.calibrationProgress, value != progress { progress = value }
        switch message.engineState {
        case "calibrating": if phase != .calibrating { phase = .calibrating }
        case "running": if phase != .watching { phase = .watching }
        case "idle" where message.failure != nil:
            failure = message.failure!
            session = message.session
            phase = .calibrationFailed
            camera.stop()
        default: break
        }
        guard isLive else { settle(); return }
        let shoulders = smooth(lean, fresh[Part.shoulders.rawValue]?.displayAngleDeg), head = smooth(headLean, fresh[Part.head.rawValue]?.displayAngleDeg)
        if shoulders != lean { lean = shoulders }
        if head != headLean { headLean = head }
        let part = Part.allCases.filter { fresh[$0.rawValue]?.past == true }.max { fresh[$0.rawValue]!.share < fresh[$1.rawValue]!.share }
        if part == flagged { candidate = nil } else if candidate?.part != part || candidate == nil { candidate = (part, Date()) }
        else if Date().timeIntervalSince(candidate!.since) > 0.8 { flagged = part; candidate = nil; if part == nil { reminded = nil } }
    }

    /// Ignores changes too small to see, so the drawing rests while the person sits still.
    private func smooth(_ old: Double, _ new: Double?) -> Double {
        guard let new else { return old }
        return abs(new - old) < 0.6 ? old : old + (new - old) * 0.45
    }

    private func settle() { lean = 0; headLean = 0; flagged = nil; reminded = nil; candidate = nil }

    private func remind(_ part: Part) {
        guard phase == .watching else { return }
        reminded = part
        NSAccessibility.post(element: NSApp as Any, notification: .announcementRequested, userInfo: [.announcement: part.advice, .priority: NSAccessibilityPriorityLevel.medium.rawValue])
        guard remindersOn else { return }
        let content = UNMutableNotificationContent()
        content.title = part.word
        content.body = part.advice
        UNUserNotificationCenter.current().add(UNNotificationRequest(identifier: "posture", content: content, trigger: nil))
    }

    // MARK: Words

    var word: String {
        switch phase {
        case .welcome: AppInfo.keel
        case .denied, .noCamera: "No camera"
        case .starting: "One moment"
        case .calibrating: "Sit as usual"
        case .calibrationFailed: "Try again"
        case .paused: "Paused"
        case .ended: "Done"
        case .engineStopped: "Stopped"
        case .watching:
            switch tracking {
            case "ok": flagged?.word ?? "Level"
            case "camera_error": "No camera"
            case "low_visibility": "Hard to see"
            default: "Can’t see you"
            }
        }
    }

    var sentence: String {
        switch phase {
        case .welcome: "\(AppInfo.keel) watches how you sit and speaks up only when a lean lasts. The video stays on this Mac and is never saved."
        case .denied: "\(AppInfo.keel) needs the camera to see how you sit. You can allow it in System Settings, under Privacy and Security."
        case .noCamera: "Connect a camera, or close the app that is using it."
        case .starting: "Turning on the camera."
        case .calibrating where !engineReady: "Getting ready. The first time can take half a minute."
        case .calibrating: tracking == "ok" ? "\(AppInfo.keel) is learning your usual position. Five seconds is enough." : lost
        case .calibrationFailed: lost
        case .paused: "The camera is off. Nothing is being measured."
        case .ended: session.tracked < 1 ? "Nothing was measured this time." : "\(AppInfo.keel) watched for \(spell(session.tracked)). The camera is off."
        case .engineStopped: "The part of \(AppInfo.keel) that measures posture closed unexpectedly. Your earlier sessions are safe."
        case .watching: tracking == "ok" ? (flagged?.advice ?? "You are close to even. Nothing to do.") : lost
        }
    }

    private var lost: String {
        switch phase == .calibrationFailed ? failure : tracking {
        case "camera_error": "The camera stopped sending pictures. Check that it is connected."
        case "low_visibility": "Your head and shoulders are hard to make out. More light in front of you helps."
        default: phase == .watching ? "Your head and shoulders need to be in view. Measuring starts again when you are back."
            : "\(AppInfo.keel) needs to see your head and shoulders. Move back a little, or tilt the screen."
        }
    }

    var widgetLine: String {
        let part = flagged ?? .shoulders
        if isLive, let check = checks[part.rawValue], let reading = part.reading(check) { return "\(part.name) \(reading) \(part.unit)" }
        return cameraOn ? "Not measuring yet" : "Camera off"
    }
}
