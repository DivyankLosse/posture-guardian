import Core
import SwiftUI

/// One window. The sun belongs to no screen: it crosses the sky on the week, stands behind the pose and becomes the timer.
struct RootView: View {
    @Bindable var model: Model
    @Environment(\.colorScheme) private var scheme
    @Environment(\.accessibilityReduceMotion) private var still

    private var landscape: Bool { model.stage == .finished || (model.stage == .off && model.tab == .week) }
    private var tone: String { model.stage == .finished ? Sky.name(day: 6, dark: scheme == .dark) : Sky.name(day: model.day, dark: scheme == .dark) }

    var body: some View {
        GeometryReader { space in
            let size = space.size
            ZStack(alignment: .topLeading) {
                if landscape { SkyView(tone: tone).id(tone).transition(.opacity) } else { Plate(size: size).transition(.opacity) }
                Sun(model: model, size: size, landscape: landscape, tone: tone)
                if landscape { ground(size).transition(still ? .opacity : .move(edge: .bottom).combined(with: .opacity)) }
                if model.profile == nil || model.editing != nil { GettingStarted(model: model, only: model.editing).frame(width: size.width, height: size.height).transition(.opacity) }
                else { screen(size) }
            }
            .animation(still ? .easeInOut(duration: 0.2) : .spring(duration: 0.9, bounce: 0.08), value: model.stage)
            .animation(still ? .easeInOut(duration: 0.2) : .spring(duration: 0.8, bounce: 0.08), value: model.tab)
            .animation(.easeInOut(duration: still ? 0.15 : 0.5), value: model.profile == nil || model.editing != nil)
            .animation(still ? nil : .spring(duration: 0.9, bounce: 0), value: model.day)
        }
        .foregroundStyle(SunfoldColor.ink)
        .frame(minWidth: 1020, minHeight: 680)
        .ignoresSafeArea()
        .testFeedTag(model.camera.testFolder != nil)
        .sheet(isPresented: Binding { model.license.asking } set: { model.license.asking = $0 }) {
            ActivationSheet(store: model.license, title: .title(30), ink: SunfoldColor.ink, back: SunfoldColor.card, warn: SunfoldColor.ember, primary: Main(), secondary: Chip(on: false))
        }
    }

    @ViewBuilder private func ground(_ size: CGSize) -> some View {
        let k = Ground.scale(size)
        if model.stage == .finished {
            let camera = 820.0, x = camera + size.width / k * 0.72
            Hills(tone: tone, camera: camera, size: size, figure: person("seated-v2", x: x, height: 400, waist: 0.655, shadow: 0.6, k: k))
        } else {
            let camera = Ground.camera(day: model.day, size), today = model.today ?? 0
            Hills(tone: tone, camera: camera, size: size, stops: true, done: model.library?.completed ?? [], today: model.today, labels: model.library?.programme.days.map(\.label) ?? [],
                  pick: { model.day = $0 }, figure: person("welcome-v2", x: max(Ground.stops[min(today, 6)] + 110, size.width / k * 0.7), height: 452, waist: 0.36, shadow: 1.5, k: k))
                .accessibilityHidden(model.profile == nil || model.editing != nil)
        }
    }

    private func person(_ name: String, x: Double, height: Double, waist: Double, shadow: Double, k: Double) -> some View {
        let y = Ground.path(x) + (name == "welcome-v2" ? -4 : 24)
        let w = bundledPicture("concept-\(name).webp").map { height * $0.size.width / $0.size.height } ?? 0
        return ZStack(alignment: .topLeading) {
            if w > 0 {
                ContactShadow().frame(width: w * shadow * 1.3 * k, height: 34 * k).offset(x: (x - w * shadow * 0.62) * k, y: (y - 21) * k)
                Figure(name: name, height: height * k, waist: waist).offset(x: (x - w / 2) * k, y: (y - height) * k)
                    .brightness(scheme == .dark ? -0.1 : 0)
            }
        }
    }

    @ViewBuilder private func screen(_ size: CGSize) -> some View {
        if model.stage == .off {
            HStack(spacing: 0) {
                Sidebar(model: model)
                switch model.tab {
                case .week: WeekScreen(model: model)
                case .poses: PosesScreen(model: model, size: size)
                case .log: LogScreen(model: model)
                case .you: ProfilePage(model: model).padding(.top, 42).padding(.leading, 18).background(SunfoldColor.bg)
                }
            }
            .transition(.opacity)
        } else if model.stage == .finished {
            FinishScreen(model: model).transition(.opacity)
        } else {
            PracticeScreen(model: model, size: size).transition(.opacity)
        }
    }
}

struct Plate: View {
    var size: CGSize
    var body: some View {
        VStack(spacing: 0) {
            SunfoldColor.bg
            LinearGradient(colors: [SunfoldColor.floor, SunfoldColor.floor2], startPoint: .top, endPoint: .bottom).frame(height: size.height * 0.28)
        }
    }
}

struct Sun: View {
    var model: Model, size: CGSize, landscape: Bool, tone: String
    private var practising: Bool { model.practising && model.stage != .setup }

    var body: some View {
        let place = self.place
        ZStack {
            if landscape { Circle().fill(RadialGradient(colors: [Sky.colour(Sky.tones[tone]?.glow).opacity(0.9), Sky.colour(Sky.tones[tone]?.glow).opacity(0)], center: .center, startRadius: 0, endRadius: place.d * 2.6)).frame(width: place.d * 5.2, height: place.d * 5.2).transition(.opacity) }
            Circle().fill(RadialGradient(stops: [.init(color: SunfoldColor.sunA, location: 0), .init(color: landscape ? SunfoldColor.sunA : SunfoldColor.sunB, location: 0.7), .init(color: landscape ? SunfoldColor.sunA : SunfoldColor.sunC, location: 1)], center: UnitPoint(x: 0.34, y: 0.3), startRadius: 0, endRadius: place.d * 0.8))
                .frame(width: place.d, height: place.d)
            if practising { SunTimer(model: model).frame(width: place.d + 34, height: place.d + 34).transition(.opacity) }
        }
        .position(x: place.x, y: place.y)
        .opacity([.log, .you].contains(model.tab) && model.stage == .off ? 0 : 1)
        .accessibilityHidden(true)
    }

    private var place: (x: Double, y: Double, d: Double) {
        let w = size.width, h = size.height, k = Ground.scale(size)
        if model.stage == .finished { return (w * 0.82, h * 0.3, 116 * k) }
        if landscape { let t = 0.12 + Double(model.day) * 0.13; return (w * (0.53 + t * 0.31), h * (0.19 + pow(abs(t - 0.45) * 2, 2) * 0.17), 116 * k) }
        if practising { return (w * 0.56, h * 0.43, min(h * 0.7, w * 0.46)) }
        return (w * 0.69, h * 0.4, min(h * 0.6, w * 0.38))
    }
}

private struct Sidebar: View {
    var model: Model
    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(AppInfo.sunfold).font(.title(27)).padding(.leading, 14).padding(.bottom, 12)
            ForEach(Model.Tab.allCases, id: \.self) { tab in
                Button { model.tab = tab } label: {
                    Text(tab.rawValue).font(.system(size: 15)).frame(maxWidth: .infinity, alignment: .leading).padding(.horizontal, 14).frame(height: 40)
                        .foregroundStyle(model.tab == tab ? SunfoldColor.onButton : SunfoldColor.ink)
                        .background(model.tab == tab ? SunfoldColor.button : .clear, in: .rect(cornerRadius: 12)).contentShape(.rect)
                }
                .buttonStyle(.plain).accessibilityAddTraits(model.tab == tab ? .isSelected : [])
            }
            Spacer()
            if model.license.state != .active {
                VStack(alignment: .leading, spacing: 8) {
                    Text(model.license.line).font(.system(size: 13, weight: .medium)).fixedSize(horizontal: false, vertical: true)
                    Button("Enter key") { model.license.asking = true }.buttonStyle(Chip(on: true))
                }
                .padding(.horizontal, 14)
            }
            Text("A missed day waits here. Nothing resets.").font(.system(size: 13)).padding(14)
        }
        .padding(.horizontal, 10).padding(.top, 56).padding(.bottom, 8)
        .frame(width: 194)
        .floatingGlass(in: .rect(cornerRadius: 18))
        .padding(8)
    }
}

private struct WeekScreen: View {
    @Bindable var model: Model
    @State private var watcher: Any?
    @State private var travelled = 0.0
    @State private var small = false

    var body: some View {
        VStack(alignment: .leading, spacing: small ? 8 : 14) {
            if let programme = model.library?.programme, programme.days.indices.contains(model.day) {
                let day = programme.days[model.day]
                Text(model.greeting).font(.title(26)).padding(.bottom, -6)
                Menu {
                    ForEach(model.library?.programmes ?? []) { choice in Button(choice.title) { model.choose(programme: choice.id) } }
                } label: { Text("\(programme.title), day \(model.day + 1) of \(programme.days.count)").font(.system(size: 15)) }
                .menuStyle(.button).buttonStyle(.plain).fixedSize().help("Choose another programme")
                Text(day.label).font(.title((day.label.split(separator: " ").contains { $0.count > 9 } ? 68 : 76) - (small ? 14 : 0))).lineSpacing(-10).frame(maxWidth: 420, alignment: .leading).fixedSize(horizontal: false, vertical: true)
                    .contentTransition(.opacity).accessibilityAddTraits(.isHeader)
                Text(model.detail(day)).font(.title(22)).lineSpacing(4).frame(maxWidth: 330, alignment: .leading).fixedSize(horizontal: false, vertical: true)
                if model.weekDone {
                    Button("Start the week again") { model.again() }.buttonStyle(Main()).padding(.top, 8)
                } else if day.poses.isEmpty {
                    if model.day == model.today { Button("I have rested") { model.rested() }.buttonStyle(Main()).padding(.top, 8) }
                } else {
                    Button(model.day == model.today ? "Start today’s practice" : "Practise this day") { model.begin(day.poses, day: model.day) }.buttonStyle(Main()).padding(.top, 8)
                }
            } else if model.trouble == .engine {
                Text("Something did not start").font(.title(44))
                Text("The part of \(AppInfo.sunfold) that checks poses closed unexpectedly.").font(.title(20))
                Button("Try again") { model.reopenEngine() }.buttonStyle(Main())
            } else {
                Text("Getting ready").font(.title(76)).accessibilityAddTraits(.isHeader)
                Text("The first time can take half a minute.").font(.title(22))
            }
        }
        .padding(.leading, 42).padding(.top, small ? 52 : 74)
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
        .onGeometryChange(for: Bool.self) { $0.size.height < 780 } action: { small = $0 }      // keeps the lines above the trees
        .background { Color.clear.contentShape(.rect).gesture(DragGesture(minimumDistance: 12).onEnded { turn(by: $0.predictedEndTranslation.width) }) }
        .focusable().focusEffectDisabled()
        .onMoveCommand { if $0 == .left { step(-1) } else if $0 == .right { step(1) } }
        .onAppear {
            watcher = NSEvent.addLocalMonitorForEvents(matching: .scrollWheel) { event in
                if event.phase == .began { travelled = 0 }
                travelled += event.scrollingDeltaX
                if abs(travelled) > 90 { step(travelled < 0 ? 1 : -1); travelled = 0 }
                return event
            }
        }
        .onDisappear { if let watcher { NSEvent.removeMonitor(watcher) } }
    }

    private func turn(by x: Double) { if abs(x) > 60 { step(x < 0 ? max(1, Int(-x / 360)) : -max(1, Int(x / 360))) } }
    private func step(_ n: Int) { model.day = min(max(model.day + n, 0), (model.library?.programme.days.count ?? 1) - 1) }
}

private struct PosesScreen: View {
    @Bindable var model: Model
    var size: CGSize
    @State private var category = "standing"
    private let names = ["standing": "Standing", "balance": "Balance", "strength": "Strength", "backbend": "Backbends", "seated": "Seated", "floor": "Floor"]

    var body: some View {
        if let library = model.library, let pose = library.poses[model.chosen] {
            ZStack(alignment: .topLeading) {
                PoseOnFloor(id: model.chosen, centre: size.width * 0.69 - 214, floor: size.height * 0.755, width: size.width * 0.43, height: size.height * 0.62)
                VStack(alignment: .leading, spacing: 0) {
                    Text(pose.title).font(.title(56)).lineSpacing(-6).frame(width: 350, alignment: .leading).fixedSize(horizontal: false, vertical: true).accessibilityAddTraits(.isHeader)
                    if let sanskrit = pose.sanskrit { Text(sanskrit).font(.custom("Optima-Italic", fixedSize: 19)).padding(.top, 2) }
                    Text(pose.view == "side" ? "Side on to the camera" : "Facing the camera").font(.system(size: 14)).padding(.top, 8)
                    HStack(spacing: 14) {
                        Text("\(Int(pose.hold))").font(.title(50)).monospacedDigit()
                        Text("seconds to hold,\ncounted in good form").font(.system(size: 14)).lineSpacing(2)
                    }.padding(.vertical, 16)
                    Text("What \(AppInfo.sunfold) watches").font(.system(size: 15, weight: .semibold)).padding(.bottom, 6)
                    ForEach(pose.checks.values.sorted(), id: \.self) { label in
                        Text(label.capitalizedFirst).font(.system(size: 14)).frame(maxWidth: .infinity, minHeight: 32, alignment: .leading).overlay(alignment: .top) { Rectangle().fill(SunfoldColor.line).frame(height: 1) }
                    }
                    Button("Practise this pose") { model.begin([model.chosen]) }.buttonStyle(Main()).padding(.top, 18)
                }
                .frame(width: 270, alignment: .leading).padding(.leading, 42).padding(.top, 66)
                shelf(library).frame(maxHeight: .infinity, alignment: .bottom)
                MissingDrawing(pose: model.chosen).padding(18).frame(maxWidth: .infinity, alignment: .trailing)
            }
            .onAppear { category = pose.category }
        }
    }

    private func shelf(_ library: Library) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack(spacing: 4) {
                ForEach(["standing", "balance", "strength", "backbend", "seated", "floor"], id: \.self) { key in
                    Button(names[key]!) { category = key }.buttonStyle(Chip(on: category == key)).accessibilityAddTraits(category == key ? .isSelected : [])
                }
            }
            ScrollView(.horizontal) {
                HStack(spacing: 8) {
                    ForEach(library.poses.filter { $0.value.category == category }.sorted { (drawings[$0.key] == nil ? 1 : 0, $0.value.title) < (drawings[$1.key] == nil ? 1 : 0, $1.value.title) }, id: \.key) { id, pose in
                        Button { model.chosen = id } label: {
                            VStack(spacing: 6) {
                                if let picture = drawing(id) { Image(picture: picture).resizable().scaledToFit().frame(height: 46) }
                                Text(pose.title).font(.system(size: 13)).multilineTextAlignment(.center).lineLimit(2)
                            }
                            .frame(width: 126, height: 84)
                            .background(model.chosen == id ? SunfoldColor.card : SunfoldColor.card.opacity(0.001), in: .rect(cornerRadius: 14)).contentShape(.rect)
                        }
                        .buttonStyle(.plain).accessibilityLabel(pose.title).accessibilityAddTraits(model.chosen == id ? .isSelected : [])
                    }
                }.padding(.trailing, 30)
            }
            .scrollIndicators(.hidden)
        }
        .padding(.leading, 28).padding(.bottom, 14)
    }
}

private struct LogScreen: View {
    var model: Model
    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 0) {
                Text("Practice log").font(.title(58)).padding(.bottom, 20).accessibilityAddTraits(.isHeader)
                if model.log.isEmpty { Text("Poses you hold will be listed here.").font(.title(22)) }
                ForEach(model.logByDay, id: \.day) { day, rows in
                    Text(day).font(.title(24)).padding(.top, 22).padding(.bottom, 8)
                    ForEach(Array(rows.enumerated()), id: \.offset) { _, row in
                        HStack {
                            Text(row.title).font(.system(size: 16, weight: .medium))
                            Spacer()
                            Text(row.said).font(.system(size: 15)).foregroundStyle(SunfoldColor.ink2)
                        }
                        .frame(height: 46).overlay(alignment: .top) { Rectangle().fill(SunfoldColor.line).frame(height: 1) }
                    }
                }
            }
            .frame(maxWidth: 720, alignment: .leading).padding(.horizontal, 42).padding(.top, 66).padding(.bottom, 40).frame(maxWidth: .infinity, alignment: .leading)
        }
        .background(SunfoldColor.bg)
    }
}

private struct FinishScreen: View {
    var model: Model
    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            Text(model.wellDone).font(.title(80)).lineSpacing(-12).frame(maxWidth: 620, alignment: .leading).fixedSize(horizontal: false, vertical: true).accessibilityAddTraits(.isHeader)
            Text(model.summary).font(.title(23)).lineSpacing(4).frame(maxWidth: 600, alignment: .leading).fixedSize(horizontal: false, vertical: true)
            Button("Back to the week") { model.backToWeek() }.buttonStyle(Main()).keyboardShortcut(.defaultAction).padding(.top, 10)
        }
        .padding(.leading, 84).padding(.top, 84).frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
    }
}
