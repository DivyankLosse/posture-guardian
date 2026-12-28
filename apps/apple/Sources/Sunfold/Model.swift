import AVFoundation
import Core
import Observation
import SwiftUI

struct Pose: Decodable, Equatable {
    var name: String
    var hold: Double
    var view: String
    var hint: String?
    var category: String
    var checks: [String: String]
    /// The library writes both names together: "Tree Pose (Vrksasana)".
    var title: String { name.components(separatedBy: " (")[0] }
    var sanskrit: String? { name.contains("(") ? name.components(separatedBy: " (").last?.replacingOccurrences(of: ")", with: "") : nil }
}

struct Programme: Decodable {
    struct Day: Decodable { var label: String; var poses: [String] }
    struct Choice: Decodable, Identifiable { var id: String; var title: String; var blurb: String }
    var id: String
    var title: String
    var blurb: String
    var days: [Day]
}

struct Library: Decodable {
    var programme: Programme
    var completed: [Int]
    var today: Int?
    var programmes: [Programme.Choice]
    var poses: [String: Pose]
}

struct Practice: Decodable {
    struct Check: Decodable { var name: String; var ok: Bool; var say: String? }
    var status: String
    var good: Bool
    var checks: [Check]
    var missing: [String]
    var points: [String: [Double]]
    var held: Double
    var target: Double
    var complete: Bool
    var say: String?
}

struct LogRow: Decodable {
    var timestamp: String
    var displayName: String
    var heldSeconds: Double
    var targetSeconds: Double
    var completed: Bool
    var startedAt: String?
    var endedAt: String?
    var mode: String?
}

@MainActor @Observable
final class Model {
    enum Tab: String, CaseIterable { case week = "This week", poses = "Poses", log = "Practice log", you = "You" }
    enum Stage: Equatable { case off, setup, ready, countdown, hold, paused, between, finished }
    enum Trouble { case denied, noCamera, engine }

    private(set) var library: Library?
    private(set) var log: [LogRow] = []
    private(set) var profile = Profile.load()      // nil until the person has been welcomed
    var editing: Step?                             // the answer being changed
    var tab = Tab.week
    var day = 0                                   // the day being looked at
    var chosen = "downward_dog"                   // the pose shown on the Poses page

    private(set) var stage = Stage.off
    private(set) var plan: [String] = []
    private(set) var index = 0
    private(set) var planDay: Int?
    private(set) var count = 0
    private(set) var live: Practice?
    private(set) var held = 0.0
    private(set) var total = 0.0
    private(set) var completedPoses = 0
    private(set) var trouble: Trouble?
    #if os(macOS)
    var withCamera = true { didSet { if !withCamera { camera.stop() } } }
    #else
    let withCamera = false                        // the pose checks do not run on phones yet
    #endif
    var swapped = false
    var voice = UserDefaults.standard.bool(forKey: "voice") { didSet { UserDefaults.standard.set(voice, forKey: "voice"); if !voice { speaker.stopSpeaking(at: .word) } } }

    // The trial and key are for the desktop apps only.
    #if os(macOS)
    let license = LicenseStore(app: "sunfold")
    private var mayStart: Bool { license.allows() }
    #else
    private let mayStart = true
    #endif
    @ObservationIgnored private var underWay = false     // a practice that has started may always be picked up again
    @ObservationIgnored let camera = CameraFeed(framesPerSecond: 12)
    @ObservationIgnored private var engine: EngineClient?
    @ObservationIgnored private let speaker = AVSpeechSynthesizer()
    @ObservationIgnored private var timer: Timer?
    @ObservationIgnored private var seenSince: Date?
    @ObservationIgnored private var countEnds: Date?
    @ObservationIgnored private var countIsManual = false
    @ObservationIgnored private var resumeStage = Stage.ready
    @ObservationIgnored private var lastTick = Date()
    @ObservationIgnored private var awake: NSObjectProtocol?
    @ObservationIgnored private var leaving = false
    @ObservationIgnored private var wanted: String?

    var pose: Pose? { plan.indices.contains(index) ? library?.poses[plan[index]] : nil }
    var poseID: String? { plan.indices.contains(index) ? plan[index] : nil }
    var today: Int? { library.flatMap { $0.today } }
    var practising: Bool { ![.off, .finished].contains(stage) }
    var tracking: Bool { live?.status == "OK" }
    var cameraOn: Bool { withCamera && [.ready, .countdown, .hold, .between].contains(stage) }

    init() {
        camera.onFrame = { [weak self] buffer in
            nonisolated(unsafe) let frame = buffer
            DispatchQueue.main.async { MainActor.assumeIsolated { if let self, self.cameraOn { self.engine?.send(frame: frame) } } }
        }
        camera.onConnectionChange = { [weak self] in Task { @MainActor in self?.cameraChanged() } }
        #if os(macOS)
        NSWorkspace.shared.notificationCenter.addObserver(forName: NSWorkspace.willSleepNotification, object: nil, queue: .main) { [weak self] _ in
            MainActor.assumeIsolated { self?.pauseForSleep() }
        }
        #endif
        openEngine()
    }

    // MARK: Practice

    func begin(_ poses: [String], day: Int? = nil) {
        guard !poses.isEmpty, library != nil, mayStart else { return }
        underWay = false
        if engine == nil { openEngine() }
        guard engine != nil else { trouble = .engine; return }
        plan = poses; index = 0; planDay = day; total = 0; completedPoses = 0; held = 0; live = nil; trouble = nil; swapped = false
        engine?.send("begin")
        stage = .setup
    }

    func start() async {
        guard underWay || mayStart else { return }
        trouble = nil
        if withCamera {
            if camera.access == .undecided, await !camera.requestAccess() { trouble = .denied; return }
            guard withCamera, stage == .setup else { return }      // changed their mind while macOS was asking
            guard camera.access == .allowed else { trouble = .denied; return }
            guard camera.start() else { trouble = .noCamera; return }
        }
        awake = ProcessInfo.processInfo.beginActivity(options: [.idleDisplaySleepDisabled, .userInitiated], reason: "Guided practice")
        lastTick = Date()
        underWay = true
        timer = Timer.scheduledTimer(withTimeInterval: 0.1, repeats: true) { [weak self] _ in MainActor.assumeIsolated { self?.tick() } }
        open(index)
    }

    private func open(_ next: Int) {
        index = next; held = 0; live = nil; seenSince = nil; leaving = false
        if withCamera { engine?.send("pose", ["id": plan[next], "seconds": library?.poses[plan[next]]?.hold ?? 30]) }
        stage = .ready
        // Without the camera nothing can see that the person is ready, and the screen is out of reach: later poses count down alone.
        let alone = !withCamera && next > 0
        if alone { startCount(15, manual: true) }
        if let pose { say(pose.title + ". " + (alone ? "Take your time." : withCamera ? pose.hint ?? "Step back until your whole body is in view." : "Start when you are ready.")) }
    }

    func startCount(_ seconds: Int, manual: Bool) {
        let seconds = withCamera ? seconds : max(seconds, 10)     // time to walk to the mat
        countEnds = Date().addingTimeInterval(Double(seconds)); count = seconds; countIsManual = manual
        stage = .countdown
    }

    func togglePause() {
        if stage == .paused {
            if withCamera, !camera.start() { trouble = .noCamera; return }
            trouble = nil; seenSince = nil; live = nil; lastTick = Date()
            stage = resumeStage
        } else if [.ready, .countdown, .hold].contains(stage) {
            resumeStage = .ready     // get back into the pose first; the seconds already held are kept
            if withCamera { engine?.send("pause") }
            camera.stop()
            speaker.stopSpeaking(at: .immediate)
            stage = .paused
        }
    }

    /// Time asleep is not practice, and the camera never comes back on by itself.
    private func pauseForSleep() {
        if stage == .between { open(index + 1) }
        if stage != .paused { togglePause() }
    }

    /// Leaves this pose for the next one, or finishes.
    func advance() {
        guard practising, stage != .setup, !leaving else { return }
        leaving = true
        leavePose()
        guard index + 1 < plan.count else { finish(); return }
        if stage == .paused, withCamera { _ = camera.start() }
        stage = .between
        let next = index + 1
        DispatchQueue.main.asyncAfter(deadline: .now() + 2.2) { if self.stage == .between { self.open(next) } }
    }

    private func leavePose() {
        total += held
        if withCamera { engine?.send("leave") } else if held >= 1, let poseID { engine?.send("timed", ["id": poseID, "seconds": held]) }
    }

    private func finish() {
        close()
        if let planDay, completedPoses > 0, let id = library?.programme.id {
            engine?.send("day_done", ["programme": id, "day": planDay])
            engine?.send("library")
        }
        engine?.send("history")
        stage = .finished
        say(planDay == nil ? "Well done." : "That is today's practice. Well done.")
    }

    func stop() {
        if practising, stage != .setup, !leaving { leavePose() }
        close()
        engine?.send("history")
        stage = .off
    }

    func backToWeek() { stage = .off; tab = .week; if let today { day = today } }

    private func close() {
        timer?.invalidate(); timer = nil
        camera.stop()
        if let awake { ProcessInfo.processInfo.endActivity(awake) }
        awake = nil
        speaker.stopSpeaking(at: .immediate)
    }

    private func tick() {
        let now = Date(), gap = now.timeIntervalSince(lastTick), step = min(gap, 0.5)
        lastTick = now
        if gap > 60 { pauseForSleep(); return }
        if stage == .countdown, let countEnds {
            let left = Int(countEnds.timeIntervalSince(now).rounded(.up))
            if left <= 0 { stage = .hold; if withCamera { engine?.send("hold") }; say("Hold.") }
            else if left != count { count = left; if left <= 3 { say("\(left)") } }
        }
        if stage == .hold, !withCamera, let pose {
            held = min(held + step, pose.hold)
            if held >= pose.hold { completed() }
        }
        if cameraOn, now.timeIntervalSince(camera.lastFrame) > 2 { engine?.reportLostCamera() }
    }

    private func completed() {
        guard !leaving else { return }
        completedPoses += 1
        if index + 1 < plan.count { say("And rest.") }
        advance()
    }

    private func cameraChanged() {
        guard withCamera, practising, stage != .setup, stage != .paused, !camera.hasCamera else { return }
        togglePause()
        trouble = .noCamera
    }

    // MARK: Profile

    func keep(_ fresh: Profile) {
        let first = profile == nil, goal = profile?.goal
        profile = fresh; editing = nil
        fresh.save()
        if fresh.reminder != nil { Task { _ = await Reminder.set(fresh.reminder, name: fresh.name) } }      // the notice carries the name
        if first { tab = .week }
        if first || goal != fresh.goal { wanted = fresh.week }
        engine?.send("library")
    }

    func forget() { Profile.delete(); Task { _ = await Reminder.set(nil, name: "") }; profile = nil; tab = .week }

    /// Opens the week that fits the goal. A week already begun is left alone.
    private func followGoal() {
        guard let id = wanted, let library else { return }
        wanted = nil
        if library.programme.id != id, library.completed.isEmpty { choose(programme: id) }
    }

    // MARK: Engine

    func choose(programme id: String) { engine?.send("programme", ["id": id]) }
    /// A rest day has nothing to hold, so the person says when it is over.
    func rested() {
        guard let library else { return }
        engine?.send("day_done", ["programme": library.programme.id, "day": day])
        engine?.send("library")
        day = min(day + 1, library.programme.days.count - 1)
    }
    var weekDone: Bool { library.map { $0.today == nil && !$0.completed.isEmpty } ?? false }
    func again() { if let id = library?.programme.id { engine?.send("programme", ["id": id, "again": true]) }; day = 0 }
    func quit() { camera.stop(); engine?.closeAndWait() }

    private func openEngine() {
        #if os(iOS)
        // The system then lowers the person's music under the voice instead of stopping it.
        speaker.usesApplicationAudioSession = false
        #endif
        let client = EngineClient(app: "sunfold")
        client.onMessage = { [weak self] type, data in MainActor.assumeIsolated { self?.receive(type, data) } }
        client.onExit = { [weak self] in
            MainActor.assumeIsolated {
                guard let self else { return }
                self.engine = nil
                if self.practising { self.close(); self.stage = .setup; self.trouble = .engine }
            }
        }
        do { try client.start(); engine = client; client.send("library"); client.send("history") } catch { trouble = .engine }
    }

    func reopenEngine() { if engine == nil { openEngine() }; trouble = engine == nil ? .engine : nil; engine?.send("begin") }

    private func receive(_ type: String, _ data: Data) {
        switch type {
        case "library":
            // Pose and check names are keys here, so they must not be rewritten.
            guard let fresh = try? JSONDecoder().decode(Library.self, from: data) else { return }
            let first = library == nil || library?.programme.id != fresh.programme.id
            library = fresh
            if let pace = profile?.pace { for id in fresh.poses.keys { library?.poses[id]?.hold = max(10, (fresh.poses[id]!.hold * pace / 5).rounded() * 5) } }
            if first { day = fresh.today ?? 0 }
            followGoal()
        case "history":
            struct History: Decodable { var rows: [LogRow] }
            log = ((try? JSONDecoder.engine.decode(History.self, from: data))?.rows ?? []).reversed()
        case "practice":
            guard cameraOn, stage != .between, let message = try? JSONDecoder().decode(Practice.self, from: data) else { return }
            live = message
            follow(message)
        default: break
        }
    }

    private func follow(_ message: Practice) {
        let seen = message.status == "OK"
        switch stage {
        case .ready:
            if !seen { seenSince = nil } else if seenSince == nil { seenSince = Date() }
            else if Date().timeIntervalSince(seenSince!) > 1.2 { startCount(5, manual: false) }
        case .countdown:
            if !seen, !countIsManual { seenSince = nil; stage = .ready }
        case .hold:
            held = message.held
            if let line = message.say { say(line) }
            if message.complete { completed() }
        default: break
        }
    }

    private func say(_ text: String) {
        guard voice else { return }
        if speaker.isSpeaking { speaker.stopSpeaking(at: .word) }
        let line = AVSpeechUtterance(string: text)
        line.rate = 0.46
        speaker.speak(line)
    }

    // MARK: Words

    /// One short line, large enough to read from the mat.
    var cue: String {
        switch stage {
        case .ready:
            if !withCamera { return "Get into place" }
            return live == nil ? "Finding you" : tracking ? "Good, stay there" : "Step into view"
        case .countdown: return "Get into the pose"
        case .between: return "Rest"
        case .paused: return trouble == .noCamera ? "No camera" : "Paused"
        case .hold:
            if !withCamera { return "Breathe" }
            if live?.status == "CAMERA_ERROR" { return "No picture from the camera" }
            if !tracking { return "Step back into view" }
            if live?.good == true { return "That’s it" }
            return live?.checks.first { !$0.ok && $0.say != nil }?.say ?? "Adjust the pose"
        default: return ""
        }
    }
}

func spoken(_ seconds: Double) -> String {
    let s = Int(seconds.rounded()), m = s / 60, r = s % 60
    let sec = "\(r) second\(r == 1 ? "" : "s")", min = "\(m) minute\(m == 1 ? "" : "s")"
    return m == 0 ? sec : r == 0 ? min : "\(min) \(sec)"
}
