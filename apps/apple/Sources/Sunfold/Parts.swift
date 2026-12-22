import Core
import SwiftUI

extension Font {
    static func title(_ size: CGFloat) -> Font { .custom("Optima-Regular", fixedSize: size) }
}

func drawing(_ pose: String?) -> AppPicture? { pose.flatMap { drawings[$0] }.flatMap { bundledPicture("concept-\($0).webp") } }

/// The ring round the sun. Full when the hold is done; dashed while the timer waits for the person.
struct SunTimer: View {
    var model: Model, width = 12.0
    @Environment(\.accessibilityReduceMotion) private var still
    var body: some View {
        let target = model.pose?.hold ?? 1, waiting = model.stage != .hold || (model.withCamera && model.live?.good != true)
        ZStack {
            Circle().stroke(SunfoldColor.ring, style: StrokeStyle(lineWidth: width, lineCap: .round, dash: waiting ? [2, width * 1.7] : []))
            Circle().trim(from: 0, to: min(model.held / target, 1)).stroke(SunfoldColor.ember, style: StrokeStyle(lineWidth: width, lineCap: .round)).rotationEffect(.degrees(-90))
                .animation(still ? nil : .linear(duration: 0.15), value: model.held)
        }
    }
}

extension String { var capitalizedFirst: String { prefix(1).uppercased() + dropFirst() } }

/// The instructor on the floor in front of the sun, with a shadow under the points that touch it.
struct PoseOnFloor: View {
    var id: String?
    var centre: Double, floor: Double, width: Double, height: Double
    var body: some View {
        if let picture = drawing(id) {
            let ratio = picture.size.width / picture.size.height, tall = min(height, width / ratio), full = ratio < 0.6 ? tall : min(tall, height * (ratio > 2 ? 0.46 : 0.86))
            ZStack(alignment: .bottom) {
                ContactShadow().frame(width: full * ratio * (ratio < 0.6 ? 1.1 : 1.14), height: 44).offset(y: 18)
                Image(picture: picture).resizable().interpolation(.high).frame(width: full * ratio, height: full)
            }
            .id(id).transition(.opacity)
            .position(x: centre, y: floor - full / 2 + 22)
            .accessibilityHidden(true)
        }
    }
}

/// Shown only where a pose has no drawing yet.
struct MissingDrawing: View {
    var pose: String?
    var body: some View {
        if drawing(pose) == nil { Text("No drawing for this pose yet").font(.system(size: 12)).padding(.horizontal, 9).frame(height: 24).background(SunfoldColor.card, in: .rect(cornerRadius: 6)).foregroundStyle(SunfoldColor.ink) }
    }
}

struct Main: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label.font(.system(size: 17, weight: .semibold)).padding(.horizontal, 28).frame(minHeight: 52)
            .foregroundStyle(SunfoldColor.onButton).background(SunfoldColor.button, in: .capsule).contentShape(.capsule)
            .scaleEffect(configuration.isPressed ? 0.97 : 1)
    }
}

struct Chip: ButtonStyle {
    var on: Bool
    func makeBody(configuration: Configuration) -> some View {
        configuration.label.font(.system(size: 13, weight: on ? .semibold : .regular)).padding(.horizontal, 12).frame(height: 30)
            .foregroundStyle(on ? SunfoldColor.onButton : SunfoldColor.ink).background(on ? SunfoldColor.button : .clear, in: .capsule).contentShape(.capsule)
    }
}

extension Model {
    /// What a day holds, in one sentence.
    func detail(_ day: Programme.Day) -> String {
        let poses = day.poses.compactMap { library?.poses[$0] }
        guard !poses.isEmpty else { return "Nothing to hold today. Rest is part of the week." }
        return "\(poses.map(\.title).formatted(.list(type: .and))). \(spoken(poses.reduce(0) { $0 + $1.hold }).capitalizedFirst) of holding."
    }

    var summary: String {
        let some = completedPoses < plan.count ? " \(completedPoses) of \(plan.count) poses held to the end." : ""
        let held = (total < 1 ? "No time was counted." : withCamera ? "You held good form for \(spoken(total))." : "You practised for \(spoken(total)), without the camera.") + some
        guard let library, planDay != nil, let next = library.today, library.programme.days.indices.contains(next) else { return held }
        let came = profile?.came.map { " You came \($0), and you showed up." } ?? ""
        return held + came + " Next is \(library.programme.days[next].label), whenever you are ready."
    }

    /// The first words after a practice.
    var wellDone: String {
        let name = profile?.name ?? ""
        return name.isEmpty ? "Well done" : "Well done, \(name)"
    }

    /// Seconds left or left to count, when there is a number to show.
    var number: String? {
        switch stage {
        case .countdown: "\(count)"
        case .hold, .paused: "\(max(0, Int(((pose?.hold ?? 0) - held).rounded(.up))))"
        default: nil
        }
    }

    var logByDay: [(day: String, rows: [LogRow])] {
        var out: [(day: String, rows: [LogRow])] = []
        for row in log {
            let name = moment(row.timestamp)?.formatted(.dateTime.weekday(.wide).day().month(.wide)) ?? "Earlier"
            if out.last?.day == name { out[out.count - 1].rows.append(row) } else { out.append((name, [row])) }
        }
        return out
    }
}

private func moment(_ text: String?) -> Date? {
    let reader = ISO8601DateFormatter(); reader.formatOptions = [.withInternetDateTime, .withFractionalSeconds]
    return text.flatMap(reader.date(from:))
}

extension LogRow {
    var title: String { displayName.components(separatedBy: " (")[0] }
    /// Seconds practised: good form where the camera checked it, otherwise the time on the timer.
    var practised: Double {
        guard mode == "timer" else { return heldSeconds }
        guard let from = moment(startedAt), let to = moment(endedAt) else { return 0 }
        return to.timeIntervalSince(from)
    }
    /// Form is only claimed when the camera checked it.
    var said: String {
        if mode == "timer" { return "\(spoken(practised).capitalizedFirst) with the timer" }
        return completed ? "Held the full \(spoken(targetSeconds))" : "Held \(spoken(heldSeconds)) of \(spoken(targetSeconds))"
    }
}

/// One plain sentence about the last seven days.
func lastSevenDays(_ log: [LogRow], now: Date = .now) -> String {
    let calendar = Calendar.current, first = calendar.date(byAdding: .day, value: -6, to: calendar.startOfDay(for: now))!
    let recent = log.compactMap { row in moment(row.timestamp).flatMap { $0 >= first ? (calendar.startOfDay(for: $0), row.practised) : nil } }
    let days = Set(recent.map(\.0)).count
    return days == 0 ? "No practice in the last seven days." : "\(spoken(recent.reduce(0) { $0 + $1.1 }).capitalizedFirst) on \(days) \(days == 1 ? "day" : "days") in the last week."
}
