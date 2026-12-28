import Core
import SwiftUI

struct MainWindow: View {
    @Bindable var model: Model
    @Environment(\.accessibilityReduceMotion) private var still
    @Environment(\.colorScheme) private var scheme
    @State private var open: Part? = .shoulders

    var body: some View {
        ZStack(alignment: .top) {
            switch model.tab {
            case .now: now
            case .history: HistoryScreen(model: model)
            case .report: ReportScreen(model: model)
            case .setup: SetupScreen(model: model)
            }
            toolbar.environment(\.colorScheme, model.tab == .history ? .dark : scheme)
        }
        .onChange(of: model.tab) { if [.history, .report].contains(model.tab) { model.askHistory() } }
        .frame(minWidth: 1020, minHeight: 700)
        .ignoresSafeArea()
        .testFeedTag(model.camera.testFolder != nil)
        .sheet(isPresented: Binding { model.license.asking } set: { model.license.asking = $0 }) {
            ActivationSheet(store: model.license, title: .keel(24, .medium), ink: KeelColor.ink, back: KeelColor.panel, warn: KeelColor.rust, primary: Pill(filled: true), secondary: Pill(filled: false))
        }
    }

    private var toolbar: some View {
        ZStack {
            HStack(spacing: 2) {
                ForEach(Model.Tab.allCases, id: \.self) { tab in
                    Button(tab.rawValue) { model.tab = tab }
                        .buttonStyle(Pill(filled: model.tab == tab))
                        .accessibilityAddTraits(model.tab == tab ? .isSelected : [])
                }
            }
            .padding(3)
            .floatingGlass(in: .capsule)
            HStack {
                if model.tab == .now, model.license.state != .active {
                    HStack(spacing: 10) {
                        Text(model.license.line).foregroundStyle(KeelColor.ink2)
                        Button("Enter key") { model.license.asking = true }.buttonStyle(.plain).underline().foregroundStyle(KeelColor.ink).padding(.vertical, 8).contentShape(.rect)
                    }
                    .font(.system(size: 12))
                    .padding(.leading, 72)      // clear of the window buttons
                }
                Spacer()
                HStack(spacing: 10) {
                    Circle().fill(model.cameraOn ? KeelColor.live : KeelColor.idle).frame(width: 8, height: 8)
                    Text(model.cameraOn ? "Camera on" : "Camera off")
                    if model.canPause {
                        Button(model.phase == .paused ? "Resume" : "Pause") { model.togglePause() }.buttonStyle(Pill(filled: true))
                    }
                }
                .font(.system(size: 13))
                .padding(.leading, 14).padding(.trailing, model.canPause ? 4 : 14).frame(height: 36)
                .floatingGlass(in: .capsule)
            }
        }
        .padding(.horizontal, 20).padding(.top, 12)
    }

    private var now: some View {
        ZStack(alignment: .topLeading) {
            Horizon(model: model)
            VStack(alignment: .leading, spacing: 18) {
                Text(model.sentence)
                    .font(.keel(25)).kerning(-0.4).lineSpacing(3)
                    .foregroundStyle(KeelColor.ink)
                    .frame(maxWidth: 400, alignment: .leading)
                    .fixedSize(horizontal: false, vertical: true)
                actions
            }
            .padding(.leading, 48).padding(.top, 92)
            .accessibilityElement(children: .contain)
            .accessibilityLabel(model.word)
            if model.phase == .watching || model.phase == .paused {
                panels.frame(width: 264).frame(maxWidth: .infinity, alignment: .trailing).padding(.trailing, 24).padding(.top, 72)
            }
            GeometryReader { space in
                below.padding(.horizontal, 24).padding(.leading, 24).padding(.bottom, 24)
                    .frame(height: max(236, space.size.height * 0.306) - 26)
                    .frame(maxHeight: .infinity, alignment: .bottom)
            }
        }
    }

    @ViewBuilder private var actions: some View {
        switch model.phase {
        case .welcome: Button("Turn on the camera") { go() }.buttonStyle(Big())
        case .calibrationFailed, .engineStopped, .noCamera: Button("Try again") { go() }.buttonStyle(Big())
        case .denied: Button("Open System Settings") { CameraFeed.openSystemSettings() }.buttonStyle(Big())
        case .ended: Button("Start a new session") { go() }.buttonStyle(Big())
        case .calibrating, .starting:
            ProgressView(value: model.progress).tint(KeelColor.ember).frame(width: 240).accessibilityLabel("Learning your usual position")
        default: EmptyView()
        }
    }
    private func go() { Task { await model.begin() } }

    private var panels: some View {
        VStack(spacing: 8) {
            ForEach(Part.allCases) { part in
                PartPanel(part: part, check: model.isLive ? model.checks[part.rawValue] : nil, live: model.isLive, open: open == part) {
                    withAnimation(still ? nil : .spring(duration: 0.38, bounce: 0.1)) { open = open == part ? nil : part }
                }
            }
        }
    }

    private var below: some View {
        HStack(alignment: .bottom, spacing: 34) {
            VStack(alignment: .leading, spacing: 4) {
                Text(model.phase == .ended ? "Last session" : "This session").font(.system(size: 13)).foregroundStyle(KeelColor.onGround2)
                Duration(seconds: model.session.tracked)
                if model.canPause {
                    Button("End session") { model.end() }.buttonStyle(.plain).font(.system(size: 13, weight: .medium)).underline().foregroundStyle(KeelColor.onGround)
                        .padding(.vertical, 4).contentShape(.rect)
                } else { Text("time measured").font(.system(size: 13)).foregroundStyle(KeelColor.onGround2).padding(.vertical, 4) }
            }
            .frame(width: 200, alignment: .leading)
            Lanes(segments: model.session.segments, start: model.session.start, end: model.session.end)
            Reminders(session: model.session)
        }
        .frame(maxHeight: .infinity, alignment: .bottom)
    }
}

private struct Duration: View {
    var seconds: Double
    var body: some View {
        let total = Int(seconds.rounded()), m = total / 60, h = m / 60
        HStack(alignment: .firstTextBaseline, spacing: 4) {
            if h > 0 { number(h); unit("h") }
            if m > 0 || h > 0 { number(m % 60); unit("m") } else { number(total); unit("s") }
        }
        .foregroundStyle(KeelColor.onGround)
        .accessibilityElement().accessibilityLabel(spell(seconds))
    }
    private func number(_ n: Int) -> some View { Text("\(n)").font(.keel(52, .light)).kerning(-2).monospacedDigit() }
    private func unit(_ s: String) -> some View { Text(s).font(.keel(24, .light)).foregroundStyle(KeelColor.onGround2) }
}

private struct Reminders: View {
    var session: Session
    var body: some View {
        VStack(alignment: .leading) {
            HStack {
                Text("Reminders").font(.system(size: 14, weight: .medium))
                Spacer()
                ZStack { Circle().strokeBorder(lineWidth: 1.5); Rectangle().frame(width: 28, height: 1.5).rotationEffect(.degrees(-17)) }.frame(width: 32, height: 32).accessibilityHidden(true)
            }
            Spacer(minLength: 0)
            Text("\(session.reminderCount)").font(.keel(64, .light)).kerning(-3)
            Text(detail).font(.system(size: 13)).fixedSize(horizontal: false, vertical: true)
        }
        .foregroundStyle(KeelColor.onEmber)
        .padding(.horizontal, 18).padding(.vertical, 15)
        .frame(width: 236, height: 172)
        .background(RadialGradient(stops: [.init(color: KeelColor.glowA, location: 0), .init(color: KeelColor.glowB, location: 0.34), .init(color: KeelColor.ember, location: 0.74), .init(color: KeelColor.glowC, location: 1)], center: UnitPoint(x: 0.88, y: 0.04), startRadius: 0, endRadius: 290), in: .rect(cornerRadius: 20))
        .accessibilityElement(children: .combine)
    }
    private var detail: String {
        guard session.reminderCount > 0 else { return "None so far. \(AppInfo.keel) waits 30 seconds before it says anything." }
        let names = Part.allCases.filter { session.reminders[$0.rawValue] != nil }.map { $0.name.lowercased() }
        return "For \(names.formatted(.list(type: .and))). Longest \(spell(session.longest))."
    }
}

private struct PartPanel: View {
    var part: Part, check: Check?, live: Bool, open: Bool, toggle: () -> Void
    private var past: Bool { check?.past == true }
    private var reading: String? { check.flatMap(part.reading) }

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            Button(action: toggle) {
                HStack {
                    Text(part.name).font(.system(size: 15, weight: .medium)).foregroundStyle(KeelColor.ink)
                    Spacer()
                    Text(status).font(.keel(14, past ? .semibold : .regular)).foregroundStyle(past ? KeelColor.rust : KeelColor.ink2)
                }
                .padding(.horizontal, 18).frame(height: 46).contentShape(.rect)
            }
            .buttonStyle(.plain)
            .accessibilityValue(open ? "Expanded" : "Collapsed")
            if open { detail.padding(.horizontal, 18).padding(.bottom, 16) }
        }
        .background(KeelColor.panel.opacity(open ? 1 : 0.88), in: .rect(cornerRadius: 18))
        .clipShape(.rect(cornerRadius: 18))
        .shadow(color: .black.opacity(open ? 0.12 : 0), radius: 18, y: 10)
    }

    private var status: String {
        guard live else { return "–" }
        guard let reading else { return "not visible" }
        return open ? (past ? "past limit" : "in range") : reading
    }

    @ViewBuilder private var detail: some View {
        if let check, let reading {
            VStack(alignment: .leading, spacing: 8) {
                HStack(alignment: .firstTextBaseline, spacing: 8) {
                    Text(reading).font(.keel(48, .light)).kerning(-2).monospacedDigit().foregroundStyle(KeelColor.ink)
                    Text(part.unit).font(.system(size: 13)).foregroundStyle(KeelColor.ink2)
                }
                Rail(share: check.share)
                Text("Past the mark for 30 seconds, and \(AppInfo.keel) tells you.").font(.system(size: 13)).foregroundStyle(KeelColor.ink2).fixedSize(horizontal: false, vertical: true)
            }
        } else {
            Text(live && part == .trunk ? "Your hips are out of frame, so \(AppInfo.keel) cannot judge this. That is normal at a desk." : "No measurement right now.")
                .font(.system(size: 13)).foregroundStyle(KeelColor.ink2).fixedSize(horizontal: false, vertical: true)
        }
    }
}

/// How close a reading is to its limit. No numbers: the engine's limit is not in the degrees shown above it.
private struct Rail: View {
    var share: Double
    var body: some View {
        Canvas { context, size in
            func tick(_ x: CGFloat, _ top: CGFloat, _ colour: Color, _ width: CGFloat) { context.stroke(Path { $0.move(to: CGPoint(x: x, y: size.height)); $0.addLine(to: CGPoint(x: x, y: top)) }, with: .color(colour), lineWidth: width) }
            for i in 0...40 { tick(2 + CGFloat(i) / 40 * (size.width - 4), i % 10 == 0 ? 12 : 18, KeelColor.ink.opacity(i > 20 ? 0.25 : 0.6), 1) }
            tick(size.width / 2, 2, KeelColor.ember, 2.5)
            tick(2 + min(share / 2, 1) * (size.width - 4), 0, KeelColor.ink, 3.5)
        }
        .frame(height: 26)
        .accessibilityElement().accessibilityLabel("\(Int(share * 100)) percent of the way to the limit")
    }
}

struct HistoryScreen: View {
    var model: Model
    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 26) {
                Text("History").font(.keel(64, .medium)).kerning(-2).foregroundStyle(KeelColor.onGround)
                if model.history.isEmpty {
                    Text("Your sessions will appear here once \(AppInfo.keel) has measured one.").font(.keel(20)).foregroundStyle(KeelColor.onGround2)
                }
                ForEach(model.history) { row in
                    HStack(alignment: .center, spacing: 30) {
                        VStack(alignment: .leading, spacing: 4) {
                            Text(row.start.map { Date(timeIntervalSince1970: $0).formatted(.dateTime.weekday(.wide).day().month()) } ?? "").font(.keel(18, .medium)).foregroundStyle(KeelColor.onGround)
                            Text("\(spell(row.trackedSeconds)), \(row.reminders) reminder\(row.reminders == 1 ? "" : "s")").font(.system(size: 14)).foregroundStyle(KeelColor.onGround2)
                        }
                        .frame(width: 230, alignment: .leading)
                        Lanes(segments: row.segments, start: row.start, end: row.end, parts: [.shoulders, .head, .height])
                    }
                    .padding(.bottom, 18)
                    .overlay(alignment: .bottom) { Rectangle().fill(KeelColor.onGround.opacity(0.14)).frame(height: 1) }
                }
            }
            .frame(maxWidth: 980, alignment: .leading).frame(maxWidth: .infinity).padding(.horizontal, 48).padding(.top, 92).padding(.bottom, 48)
        }
        .background(KeelColor.ground)
    }
}

struct ReportScreen: View {
    var model: Model
    @State private var back = 0
    @State private var failed = false
    private func day(_ iso: String) -> Date { (try? Date.ISO8601FormatStyle(timeZone: .current).year().month().day().parse(iso)) ?? .distantPast }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 30) {
                Text("Report").font(.keel(64, .medium)).kerning(-2)
                if let week = model.reports.indices.contains(back) ? model.reports[back] : model.reports.first { content(week) }
                else { Text("Getting your weeks.").font(.keel(20)).foregroundStyle(KeelColor.ink2) }
            }
            .foregroundStyle(KeelColor.ink)
            .frame(maxWidth: 980, alignment: .leading).frame(maxWidth: .infinity).padding(.horizontal, 48).padding(.top, 92).padding(.bottom, 48)
        }
        .background(LinearGradient(colors: [KeelColor.sky, KeelColor.sky2], startPoint: .top, endPoint: .bottom))
        .alert("The report could not be saved. Try another folder.", isPresented: $failed) {}
    }

    @ViewBuilder private func content(_ week: WeekReport) -> some View {
        HStack(spacing: 8) {
            Button("Earlier") { back += 1 }.buttonStyle(Pill(filled: false)).padding(.leading, -16).disabled(back + 1 >= model.reports.count).opacity(back + 1 >= model.reports.count ? 0.4 : 1)
            Text("\(day(week.start).formatted(.dateTime.day().month(.wide))) to \(day(week.end).formatted(.dateTime.day().month(.wide)))").font(.keel(19, .medium)).fixedSize()
            Button("Later") { back -= 1 }.buttonStyle(Pill(filled: false)).disabled(back == 0).opacity(back == 0 ? 0.4 : 1)
            Spacer()
            Button("Save report") { save(week) }.buttonStyle(Pill(filled: true)).disabled(week.level == nil).opacity(week.level == nil ? 0.4 : 1)
        }
        Text(week.summary).font(.keel(25)).kerning(-0.4).lineSpacing(3).frame(maxWidth: 700, alignment: .leading).fixedSize(horizontal: false, vertical: true)
        if let level = week.level {
            HStack(alignment: .top, spacing: 54) {
                figure("Time measured", spell(week.tracked))
                figure("Inside your limits", level >= 1 ? "100%" : "\(min(99, Int((level * 100).rounded())))%")
                figure("Reminders", "\(week.reminders)")
                figure("Longest lean", week.longest > 0 ? spell(week.longest) : "None")
            }
            HStack(alignment: .top, spacing: 60) {
                chart(week)
                checks(week).frame(width: 330)
            }
            if let tip = week.tip {
                VStack(alignment: .leading, spacing: 6) { Text("Try this next week").font(.keel(19, .medium)); Text(tip).font(.system(size: 15)).foregroundStyle(KeelColor.ink2) }
            }
        }
        Text("A session is added when you end it. It keeps the limits it was measured with, so a new sensitivity counts fully only for new sessions. The report has no name and no pictures in it, and stays on this Mac until you share it.")
            .font(.system(size: 13)).foregroundStyle(KeelColor.ink2).frame(maxWidth: 640, alignment: .leading).fixedSize(horizontal: false, vertical: true)
    }

    private func figure(_ name: String, _ value: String) -> some View {
        VStack(alignment: .leading, spacing: 4) { Text(name).font(.system(size: 13)).foregroundStyle(KeelColor.ink2); Text(value).font(.keel(34, .light)).kerning(-1).monospacedDigit() }.accessibilityElement(children: .combine)
    }

    private func chart(_ week: WeekReport) -> some View {
        let most = max(week.days.map(\.tracked).max() ?? 1, 1)
        return VStack(alignment: .leading, spacing: 12) {
            HStack(alignment: .bottom, spacing: 14) {
                ForEach(week.days) { one in
                    VStack(spacing: 8) {
                        VStack(spacing: 2) {
                            if one.past > 0 { RoundedRectangle(cornerRadius: 4).fill(KeelColor.ember).frame(height: max(4, 150 * one.past / most)) }
                            RoundedRectangle(cornerRadius: 4).fill(KeelColor.ink.opacity(one.tracked > 0 ? 0.32 : 0.12)).frame(height: max(3, 150 * (one.tracked - one.past) / most))
                        }
                        .frame(height: 160, alignment: .bottom)
                        Text(day(one.day).formatted(.dateTime.weekday(.abbreviated))).font(.system(size: 13)).foregroundStyle(KeelColor.ink2)
                    }
                    .frame(maxWidth: .infinity)
                    .help(one.tracked > 0 ? "\(spell(one.tracked)) measured, \(spell(one.past)) past a limit" : "Nothing measured")
                    .accessibilityElement().accessibilityLabel(day(one.day).formatted(.dateTime.weekday(.wide)))
                    .accessibilityValue(one.tracked > 0 ? "\(spell(one.tracked)) measured, \(spell(one.past)) past a limit" : "Nothing measured")
                }
            }
            HStack(spacing: 18) { key(KeelColor.ink.opacity(0.32), "Inside your limits"); key(KeelColor.ember, "Past a limit") }
        }
    }
    private func key(_ colour: Color, _ text: String) -> some View { HStack(spacing: 6) { RoundedRectangle(cornerRadius: 3).fill(colour).frame(width: 12, height: 12); Text(text).font(.system(size: 13)).foregroundStyle(KeelColor.ink2) }.accessibilityHidden(true) }

    private func checks(_ week: WeekReport) -> some View {
        VStack(spacing: 0) {
            ForEach(week.parts) { part in
                HStack {
                    Text(Part(rawValue: part.check)?.name ?? "").font(.system(size: 15, weight: .medium))
                    Spacer()
                    Text(part.past > 0 ? "\(spell(part.past)) past, \(part.reminders) reminder\(part.reminders == 1 ? "" : "s")" : "Nothing long").font(.system(size: 14)).foregroundStyle(KeelColor.ink2)
                }
                .padding(.vertical, 13)
                .overlay(alignment: .top) { Rectangle().fill(KeelColor.line).frame(height: 1) }
            }
        }
    }

    private func save(_ week: WeekReport) {
        let panel = NSSavePanel()
        panel.allowedContentTypes = [.html]
        panel.nameFieldStringValue = "\(AppInfo.keel) report \(week.start)"
        guard panel.runModal() == .OK, let file = panel.url else { return }
        do { try Data(week.page.utf8).write(to: file); NSWorkspace.shared.open(file) } catch { failed = true }
    }
}

struct SetupScreen: View {
    @Bindable var model: Model
    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 0) {
                Text("Settings").font(.keel(64, .medium)).kerning(-2).padding(.bottom, 22)
                row("Sensitivity", "How small a lean counts. Low ignores small moves, high shows even slight ones. A reminder always waits 30 seconds.") {
                    HStack(spacing: 14) {
                        Slider(value: Binding { Double(model.sensitivity) } set: { model.sensitivity = Int($0) }, in: 10...100, step: 5).labelsHidden().frame(width: 220).accessibilityLabel("Sensitivity").accessibilityValue("\(model.sensitivity) percent")
                        Text("\(model.sensitivity)%").font(.keel(24, .light)).monospacedDigit().frame(width: 66, alignment: .trailing)
                    }
                }
                row("Your usual position", "\(AppInfo.keel) learns how tall you normally sit. Teach it again if you change your chair or move the camera. Keep the camera straight: a tilted one looks like a lean.") { Button("Teach again") { model.recalibrate() }.buttonStyle(Pill(filled: true)) }
                row("Floating widget", "A small level that appears while the \(AppInfo.keel) window is minimized or closed. Drag it anywhere.") { Toggle("Floating widget", isOn: $model.widgetWanted).labelsHidden().toggleStyle(.switch) }
                row("Notifications", "A notification when a lean has lasted 30 seconds. The widget changes either way.") {
                    Toggle("Notifications", isOn: Binding { model.remindersOn } set: { on in Task { await model.setReminders(on) } }).labelsHidden().toggleStyle(.switch)
                }
                row("Activation", model.license.state == .ended ? model.license.endedText : model.license.line) {
                    if model.license.state != .active { Button("Enter key") { model.license.asking = true }.buttonStyle(Pill(filled: true)) }
                }
                row("Privacy", "Pictures from the camera are measured in memory on this Mac, then dropped. \(AppInfo.keel) saves times, angles, the day your trial started and your key. It connects to nothing.") { EmptyView() }
            }
            .foregroundStyle(KeelColor.ink).tint(KeelColor.ember)
            .frame(maxWidth: 760, alignment: .leading).frame(maxWidth: .infinity).padding(.horizontal, 48).padding(.top, 92).padding(.bottom, 48)
        }
        .background(LinearGradient(colors: [KeelColor.sky, KeelColor.sky2], startPoint: .top, endPoint: .bottom))
    }
    private func row<C: View>(_ title: String, _ text: String, @ViewBuilder control: () -> C) -> some View {
        HStack(alignment: .center, spacing: 30) {
            VStack(alignment: .leading, spacing: 5) {
                Text(title).font(.keel(19, .medium))
                Text(text).font(.system(size: 14)).foregroundStyle(KeelColor.ink2).fixedSize(horizontal: false, vertical: true)
            }
            Spacer()
            control()
        }
        .padding(.vertical, 20)
        .overlay(alignment: .top) { Rectangle().fill(KeelColor.line).frame(height: 1) }
    }
}

struct Pill: ButtonStyle {
    var filled: Bool
    func makeBody(configuration: Configuration) -> some View {
        configuration.label.font(.system(size: 13)).padding(.horizontal, 16).frame(height: 30)
            .foregroundStyle(filled ? KeelColor.sky : KeelColor.ink)
            .background(filled ? KeelColor.ink : .clear, in: .capsule).contentShape(.capsule)
            .opacity(configuration.isPressed ? 0.7 : 1)
    }
}

struct Big: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label.font(.system(size: 16, weight: .semibold)).padding(.horizontal, 26).frame(height: 50)
            .foregroundStyle(KeelColor.sky).background(KeelColor.ink, in: .capsule).contentShape(.capsule)
            .scaleEffect(configuration.isPressed ? 0.97 : 1)
    }
}
