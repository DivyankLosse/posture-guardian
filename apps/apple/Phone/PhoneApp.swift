import Core
import SwiftUI

@main
struct SunfoldPhone: App {
    @State private var model = Model()
    @Environment(\.scenePhase) private var phase
    var body: some Scene {
        WindowGroup {
            PhoneRoot(model: model)
                .onChange(of: model.practising, initial: true) { UIApplication.shared.isIdleTimerDisabled = model.practising }
                // A call or another app came in front: the hold waits.
                .onChange(of: phase) { if phase == .background, [.ready, .countdown, .hold].contains(model.stage) { model.togglePause() } }
        }
    }
}

struct PhoneRoot: View {
    @Bindable var model: Model
    @Environment(\.accessibilityReduceMotion) private var still

    var body: some View {
        ZStack {
            TabView(selection: $model.tab) {
                Tab("Week", systemImage: "sun.horizon", value: Model.Tab.week) { WeekPage(model: model) }
                Tab("Poses", systemImage: "figure.yoga", value: Model.Tab.poses) { PosesPage(model: model) }
                Tab("Log", systemImage: "list.bullet", value: Model.Tab.log) { LogPage(model: model) }
                Tab("You", systemImage: "person", value: Model.Tab.you) { ProfilePage(model: model) }
            }
            .tint(SunfoldColor.ink)
            .accessibilityHidden(model.stage != .off || model.profile == nil || model.editing != nil)
            if model.stage == .setup { PlacePhone(model: model).transition(.opacity) }
            else if model.stage == .finished { FinishPage(model: model).transition(.opacity) }
            else if model.stage != .off { PracticePage(model: model).transition(.opacity) }
            if model.profile == nil || model.editing != nil { GettingStarted(model: model, only: model.editing).transition(.opacity) }
        }
        .animation(.easeInOut(duration: still ? 0.15 : 0.4), value: model.stage)
        .animation(.easeInOut(duration: still ? 0.15 : 0.5), value: model.profile == nil || model.editing != nil)
        .foregroundStyle(SunfoldColor.ink)
        .sensoryFeedback(.success, trigger: model.completedPoses) { $1 > $0 }
    }
}

// MARK: Week

private struct WeekPage: View {
    @Bindable var model: Model
    @Environment(\.colorScheme) private var scheme
    @Environment(\.accessibilityReduceMotion) private var still
    @State private var choosing = false

    var body: some View {
        GeometryReader { space in
            let safe = space.safeAreaInsets, size = CGSize(width: space.size.width + safe.leading + safe.trailing, height: space.size.height + safe.top + safe.bottom), wide = size.width > size.height
            let tone = Sky.name(day: model.day, dark: scheme == .dark)
            // Sized so the next day's stop just shows at the edge, which says there is more to the side.
            let k = wide ? size.height / 880 : min(size.width / 540, size.height / 1150), view = size.width / k
            let camera = max(min(max(Ground.stop(model.day) - view * (wide ? 0.4 : 0.24), 120), Ground.end - view), 0)
            // Sideways the instructor walks along, always in a gap between two stops and clear of the words.
            let stands = wide ? 150 + 360 * ((camera + view * 0.54 - 150) / 360).rounded() : Ground.stop(model.today ?? 0) + 205
            ZStack(alignment: .topLeading) {
                SkyView(tone: tone).id(tone).transition(.opacity)
                SkySun(tone: tone, d: wide ? 84 : 96).position(x: size.width * (wide ? 0.6 : 0.79), y: size.height * (0.2 + abs(Double(model.day) - 2.5) * 0.012))
                Hills(tone: tone, camera: camera, size: size, stops: true,
                      done: model.library?.completed ?? [], today: model.today, labels: model.library?.programme.days.map(\.label) ?? [], pick: { model.day = $0 },
                      figure: Standing(name: "welcome-v2", x: stands, height: 452, waist: 0.36, shadow: 1.5, drop: -4, k: k), zoom: k, lift: size.height * (wide ? 0.22 : 0.21))
                // Sideways the words stand in front of the hills, so a haze of the day's own sky lies behind them.
                if wide {
                    let haze = Sky.colour(Sky.tones[tone]?.sk2)
                    Ellipse().fill(EllipticalGradient(stops: [.init(color: haze.opacity(0.9), location: 0), .init(color: haze.opacity(0.78), location: 0.6), .init(color: haze.opacity(0), location: 1)]))
                        .frame(width: size.width * 0.72, height: size.height * 0.68).position(x: size.width * 0.2, y: size.height * 0.36).allowsHitTesting(false)
                }
                words(wide, size).padding(.top, safe.top + 6).padding(.leading, safe.leading + 24)
                action(wide).frame(maxWidth: wide ? 236 : 460).padding(.horizontal, 20).padding(.trailing, safe.trailing).padding(.bottom, wide ? size.height * 0.46 : safe.bottom + 14)
                    .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: wide ? .bottomTrailing : .bottom)
            }
            .frame(width: size.width, height: size.height)
            .contentShape(.rect)
            .gesture(DragGesture(minimumDistance: 14).onEnded { value in
                let x = value.predictedEndTranslation.width
                if abs(x) > 50, abs(x) > abs(value.translation.height) { model.day = min(max(model.day + (x < 0 ? 1 : -1), 0), (model.library?.programme.days.count ?? 1) - 1) }
            })
            .animation(still ? .easeInOut(duration: 0.2) : .spring(duration: 0.8, bounce: 0), value: model.day)
            .ignoresSafeArea()
        }
        .sensoryFeedback(.selection, trigger: model.day)
        .dynamicTypeSize(...DynamicTypeSize.xxLarge)      // the words stand on the drawing and have no room to scroll
        .sheet(isPresented: $choosing) { Programmes(model: model) }
    }

    @ViewBuilder private func words(_ wide: Bool, _ size: CGSize) -> some View {
        if let programme = model.library?.programme, programme.days.indices.contains(model.day) {
            let day = programme.days[model.day], longWord = day.label.count > 12 || day.label.split(separator: " ").contains { $0.count > 9 }
            VStack(alignment: .leading, spacing: 0) {
                if !wide { Text(model.greeting).font(.title(22)) }
                Button { choosing = true } label: {
                    HStack(spacing: 6) { Text("\(programme.title), day \(model.day + 1) of \(programme.days.count)").font(.subheadline); Image(systemName: "chevron.down").font(.caption2.weight(.semibold)) }.frame(minHeight: 44).contentShape(.rect)
                }
                .buttonStyle(.plain).accessibilityHint("Choose another week")
                Text(day.label).font(.title(wide ? 40 : longWord ? 46 : 56)).lineSpacing(-6).frame(maxWidth: size.width * (wide ? 0.4 : 0.62), alignment: .leading).fixedSize(horizontal: false, vertical: true).contentTransition(.opacity).accessibilityAddTraits(.isHeader)
                Text(model.detail(day)).font(.custom("Optima-Regular", size: 20, relativeTo: .title3)).lineSpacing(3).frame(maxWidth: size.width * (wide ? 0.34 : 0.5), alignment: .leading).fixedSize(horizontal: false, vertical: true).padding(.top, 10)
            }
        }
    }

    private func action(_ wide: Bool) -> some View {
        VStack(alignment: .trailing, spacing: 12) {
            if let day = model.library?.programme.days[model.day] {
                if model.weekDone { Button("Start the week again") { model.again() }.buttonStyle(Wide()) }
                else if day.poses.isEmpty { if model.day == model.today { Button("I have rested") { model.rested() }.buttonStyle(Wide()) } }
                else { Button(model.day == model.today ? "Start today’s practice" : "Practise this day") { model.begin(day.poses, day: model.day) }.buttonStyle(Wide()) }
            }
        }
    }
}

private struct Programmes: View {
    var model: Model
    @Environment(\.dismiss) private var dismiss
    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 4) {
                Text("Choose a week").font(.title(32)).padding(.horizontal, 14).accessibilityAddTraits(.isHeader)
                Text("Changing starts the new week from its first day. Your log stays.").font(.subheadline).foregroundStyle(SunfoldColor.ink2).padding(.horizontal, 14).padding(.bottom, 10)
                ForEach(model.library?.programmes ?? []) { choice in
                    let on = choice.id == model.library?.programme.id
                    Button { if !on { model.choose(programme: choice.id) }; dismiss() } label: {
                        VStack(alignment: .leading, spacing: 3) { Text(choice.title).font(.headline); Text(choice.blurb).font(.subheadline).foregroundStyle(SunfoldColor.ink2).multilineTextAlignment(.leading) }
                            .frame(maxWidth: .infinity, alignment: .leading).padding(14).background(on ? SunfoldColor.tone : .clear, in: .rect(cornerRadius: 18)).contentShape(.rect)
                    }
                    .buttonStyle(.plain).accessibilityAddTraits(on ? .isSelected : [])
                }
            }
            .padding(.horizontal, 12).padding(.top, 28).foregroundStyle(SunfoldColor.ink)
        }
        .presentationDetents([.medium, .large]).presentationDragIndicator(.visible).presentationBackground(SunfoldColor.card)
    }
}

// MARK: Poses

private let kinds = [("standing", "Standing"), ("balance", "Balance"), ("strength", "Strength"), ("backbend", "Backbends"), ("seated", "Seated"), ("floor", "Floor")]

/// Each kind of pose is one strip of ground with the instructor standing on it.
private struct PosesPage: View {
    var model: Model
    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 0) {
                    Text("Poses").font(.title(48)).padding(.horizontal, 24).accessibilityAddTraits(.isHeader)
                    ForEach(kinds, id: \.0) { key, name in
                        Text(name).font(.title(26)).padding(.horizontal, 24).padding(.top, 26).accessibilityAddTraits(.isHeader)
                        shelf(key)
                    }
                }
                .padding(.top, 12).padding(.bottom, 24)
            }
            .background(SunfoldColor.bg).toolbar(.hidden, for: .navigationBar)
            .navigationDestination(for: String.self) { PosePage(model: model, id: $0) }
        }
    }

    private func shelf(_ kind: String) -> some View {
        let poses = (model.library?.poses ?? [:]).filter { $0.value.category == kind }.sorted { (drawings[$0.key] == nil ? 1 : 0, $0.value.title) < (drawings[$1.key] == nil ? 1 : 0, $1.value.title) }
        return ScrollView(.horizontal) {
            LazyHStack(alignment: .top, spacing: 0) {
                ForEach(poses, id: \.key) { id, pose in
                    let picture = drawing(id)
                    NavigationLink(value: id) {
                        VStack(spacing: 0) {
                            ZStack(alignment: .bottom) {
                                if let picture {
                                    ContactShadow().frame(width: min(124 * picture.size.width / picture.size.height, 156) * 1.1, height: 18).offset(y: 4)
                                    Image(picture: picture).resizable().scaledToFit().frame(maxHeight: 124, alignment: .bottom).padding(.bottom, 4)
                                } else { Circle().fill(RadialGradient(colors: [SunfoldColor.sunA, SunfoldColor.sunB], center: .center, startRadius: 0, endRadius: 40)).frame(width: 64).padding(.bottom, 34) }
                            }
                            .frame(height: 140, alignment: .bottom)
                            Text(pose.title).font(.subheadline.weight(.semibold)).multilineTextAlignment(.center).padding(.top, 8)
                            Text("\(Int(pose.hold)) seconds").font(.footnote).padding(.top, 2).padding(.bottom, 14)
                        }
                        .frame(width: (picture.map { $0.size.width > $0.size.height } ?? false) ? 156 : 112).padding(.horizontal, 10).contentShape(.rect)
                    }
                    .buttonStyle(.plain).accessibilityElement(children: .combine)
                }
            }
            .padding(.horizontal, 12)
        }
        .scrollIndicators(.hidden)
        .background { VStack(spacing: 0) { Color.clear.frame(height: 122); LinearGradient(colors: [SunfoldColor.floor, SunfoldColor.floor2], startPoint: .top, endPoint: .bottom) } }
    }
}

private struct PosePage: View {
    var model: Model, id: String
    var body: some View {
        if let pose = model.library?.poses[id] {
            Panel(pose: id) {
                Text(pose.title).font(.title(38)).accessibilityAddTraits(.isHeader)
                if let sanskrit = pose.sanskrit { Text(sanskrit).font(.custom("Optima-Italic", size: 19, relativeTo: .title3)).padding(.top, 2) }
                Text("Hold for \(spoken(pose.hold)).").font(.custom("Optima-Regular", size: 21, relativeTo: .title3)).padding(.top, 14).padding(.bottom, 18)
                Text("What makes the shape").font(.headline).padding(.bottom, 8)
                ForEach(pose.checks.values.sorted(), id: \.self) { label in
                    Rectangle().fill(SunfoldColor.line).frame(height: 1)
                    Text(label.capitalizedFirst).font(.body).padding(.vertical, 11)
                }
            } action: { Button("Practise this pose") { model.begin([id]) }.buttonStyle(Wide()) }
        }
    }
}

/// The pose stands above a panel with its text; sideways, the panel moves beside it.
private struct Panel<Words: View, Action: View>: View {
    var pose: String?
    @ViewBuilder var words: Words
    @ViewBuilder var action: Action
    var body: some View {
        GeometryReader { space in
            let safe = space.safeAreaInsets, w = space.size.width + safe.leading + safe.trailing, h = space.size.height + safe.top + safe.bottom, wide = w > h
            let top = wide ? 0 : h * 0.46, d = wide ? h * 0.62 : min(w * 0.68, h * 0.34)
            ZStack(alignment: .topLeading) {
                Ground2(share: wide ? 0.26 : 0.62)
                Circle().fill(RadialGradient(stops: [.init(color: SunfoldColor.sunA, location: 0), .init(color: SunfoldColor.sunB, location: 0.7), .init(color: SunfoldColor.sunC, location: 1)], center: UnitPoint(x: 0.34, y: 0.3), startRadius: 0, endRadius: d * 0.8))
                    .frame(width: d, height: d).position(x: wide ? w * 0.75 : w / 2, y: wide ? h * 0.42 : h * 0.27).accessibilityHidden(true)
                PoseOnFloor(id: pose, centre: wide ? w * 0.75 : w / 2, floor: wide ? h * 0.8 : top - 56, width: wide ? w * 0.42 : w * 0.84, height: wide ? h * 0.7 : top * 0.72)
                VStack(spacing: 0) {
                    ScrollView { VStack(alignment: .leading, spacing: 0) { words }.frame(maxWidth: .infinity, alignment: .leading).padding(24).padding(.top, wide ? safe.top + 40 : 0) }.scrollBounceBehavior(.basedOnSize)
                    action.padding(.horizontal, 20).padding(.top, 8).padding(.bottom, max(safe.bottom, 16) + 4)
                }
                .padding(.leading, wide ? safe.leading : 0)
                .frame(width: wide ? w * 0.54 : w, height: h - top).background(SunfoldColor.card).offset(y: top)
                MissingDrawing(pose: pose).padding(.trailing, 16 + (wide ? safe.trailing : 0)).frame(width: w, alignment: .trailing).offset(y: wide ? h - 24 - max(safe.bottom, 12) : top - 36)
            }
            .frame(width: w, height: h).ignoresSafeArea()
        }
    }
}

/// The wall and the floor behind a pose.
private struct Ground2: View {
    var share: Double
    var body: some View {
        GeometryReader { space in VStack(spacing: 0) { SunfoldColor.bg; LinearGradient(colors: [SunfoldColor.floor, SunfoldColor.floor2], startPoint: .top, endPoint: .bottom).frame(height: space.size.height * share) } }
    }
}

// MARK: Practice

private struct PlacePhone: View {
    @Bindable var model: Model
    var body: some View {
        Panel(pose: model.poseID) {
            Text("Place your phone").font(.title(38)).accessibilityAddTraits(.isHeader)
            Text("Lean it on a wall or something heavy, where you can see it from your mat and your hands and feet can’t reach it. Upright or sideways both work.").font(.body).lineSpacing(3).padding(.top, 10).padding(.bottom, 18)
            Rectangle().fill(SunfoldColor.line).frame(height: 1)
            Toggle(isOn: $model.voice) { VStack(alignment: .leading, spacing: 3) { Text("Speak to me").font(.body.weight(.medium)); Text("Pose names and the last seconds, aloud.").font(.footnote).foregroundStyle(SunfoldColor.ink2) } }.tint(SunfoldColor.ember).padding(.vertical, 12)
            Rectangle().fill(SunfoldColor.line).frame(height: 1)
            // Says plainly what is missing until the pose checks run on phones.
            Text("Camera checks are not ready on phones yet").font(.body.weight(.medium)).padding(.top, 14)
            Text("\(AppInfo.sunfold) keeps time and does not check your pose. The camera stays off.").font(.footnote).foregroundStyle(SunfoldColor.ink2).padding(.top, 3)
        } action: { Button("Start") { Task { await model.start() } }.buttonStyle(Wide()) }
        .overlay(alignment: .topLeading) { GlassButton(icon: "chevron.left", label: "Back", size: 44) { model.stop() }.padding(.leading, 16).padding(.top, 8) }
    }
}

private struct PracticePage: View {
    @Bindable var model: Model
    @Environment(\.accessibilityReduceMotion) private var still
    @State private var risen = false

    var body: some View {
        GeometryReader { space in
            let safe = space.safeAreaInsets, w = space.size.width + safe.leading + safe.trailing, h = space.size.height + safe.top + safe.bottom, wide = w > h
            let d = wide ? h * 0.74 : min(w * 0.78, h * 0.4), x = wide ? w * 0.42 : w / 2, y = wide ? h * 0.47 : h * 0.345
            ZStack(alignment: .topLeading) {
                Ground2(share: wide ? 0.26 : 0.49)
                // The sun of the week comes down behind the pose and becomes the timer.
                ZStack {
                    Circle().fill(RadialGradient(stops: [.init(color: SunfoldColor.sunA, location: 0), .init(color: SunfoldColor.sunB, location: 0.7), .init(color: SunfoldColor.sunC, location: 1)], center: UnitPoint(x: 0.34, y: 0.3), startRadius: 0, endRadius: d * 0.8)).frame(width: d, height: d)
                    SunTimer(model: model, width: 8).frame(width: d + 24, height: d + 24).opacity(risen ? 1 : 0)
                }
                .scaleEffect(risen || still ? 1 : 0.3).position(x: risen || still ? x : w * 0.79, y: risen || still ? y : h * 0.2).accessibilityHidden(true)
                PoseOnFloor(id: model.poseID, centre: x, floor: wide ? h * 0.79 : y + d * 0.42, width: wide ? d * 1.3 : w * 0.88, height: d * 0.94)
                    .animation(.easeInOut(duration: still ? 0 : 0.4), value: model.poseID)
                VStack(alignment: .leading, spacing: 2) {
                    Text(model.pose?.title ?? "").font(.title(27)).accessibilityAddTraits(.isHeader)
                    if model.plan.count > 1 { Text("\(model.index + 1) of \(model.plan.count)").font(.callout.weight(.medium)) }
                }
                .frame(maxWidth: wide ? w * 0.18 : w, alignment: .leading).padding(.leading, 24 + safe.leading).padding(.top, safe.top + 8)
                MissingDrawing(pose: model.poseID).frame(width: wide ? nil : w).offset(x: wide ? 24 + safe.leading : 0, y: wide ? h - 24 - max(safe.bottom, 12) : y + d * 0.62)
                side(wide ? h * 0.36 : min(w * 0.38, h * 0.17))
                    .padding(.bottom, max(safe.bottom, 12) + 8).padding(.top, wide ? safe.top + 8 : 0).padding(.trailing, wide ? safe.trailing : 0)
                    .frame(width: wide ? w * 0.37 : w, height: wide ? h : h - (y + d * 0.62) - 30).offset(x: wide ? w * 0.63 : 0, y: wide ? 0 : y + d * 0.62 + 30)
            }
            .frame(width: w, height: h).ignoresSafeArea()
        }
        .statusBarHidden().persistentSystemOverlays(.hidden).dynamicTypeSize(...DynamicTypeSize.xxxLarge)
        .onAppear { withAnimation(.spring(duration: 0.9, bounce: 0.1)) { risen = true } }
    }

    private func side(_ size: Double) -> some View {
        VStack(spacing: 0) {
            Spacer(minLength: 0)
            if let number = model.number {
                Text(number).font(.title(size)).lineLimit(1).fixedSize().contentTransition(.identity).padding(.vertical, -size * 0.1)
                    .accessibilityLabel(model.stage == .countdown ? "Starting in \(number)" : "\(number) seconds left")
            }
            Text(model.cue).font(.title(model.number == nil ? 44 : 31)).lineLimit(1).minimumScaleFactor(0.6).padding(.horizontal, 12).accessibilityAddTraits(.updatesFrequently)
            if model.stage == .ready { Button("Start") { model.startCount(5, manual: true) }.buttonStyle(Main()).padding(.top, 14) }
            Spacer(minLength: 0)
            controls
        }
    }

    @ViewBuilder private var controls: some View {
        let row = HStack(spacing: 14) {
            GlassButton(icon: model.voice ? "speaker.wave.2.fill" : "speaker.slash.fill", label: model.voice ? "Turn the voice off" : "Turn the voice on") { model.voice.toggle() }
            GlassButton(icon: model.stage == .paused ? "play.fill" : "pause.fill", label: model.stage == .paused ? "Resume" : "Pause") { model.togglePause() }
            GlassButton(icon: "forward.end.fill", label: model.index + 1 < model.plan.count ? "Next pose" : "Finish") { model.advance() }
            if model.stage == .paused { GlassButton(icon: "xmark", label: "End here and keep what I did") { model.stop() } }
        }
        if #available(iOS 26, *) { GlassEffectContainer(spacing: 8) { row } } else { row }
    }
}

private struct FinishPage: View {
    var model: Model
    @Environment(\.colorScheme) private var scheme
    var body: some View {
        GeometryReader { space in
            let safe = space.safeAreaInsets, size = CGSize(width: space.size.width + safe.leading + safe.trailing, height: space.size.height + safe.top + safe.bottom), wide = size.width > size.height
            let tone = Sky.name(day: 6, dark: scheme == .dark), k = wide ? size.height / 760 : min(size.width / 540, size.height / 1150)
            ZStack(alignment: .topLeading) {
                SkyView(tone: tone)
                SkySun(tone: tone, d: 78).position(x: size.width * 0.8, y: size.height * (wide ? 0.25 : 0.33))
                Hills(tone: tone, camera: 820, size: size, figure: Standing(name: "seated-v2", x: 820 + size.width / k * (wide ? 0.72 : 0.54), height: 400, waist: 0.655, shadow: 0.6, drop: 24, k: k), zoom: k, lift: size.height * 0.13)
                VStack(alignment: .leading, spacing: 12) {
                    Text(model.wellDone).font(.title(54)).lineSpacing(-8).frame(maxWidth: 300, alignment: .leading).fixedSize(horizontal: false, vertical: true).accessibilityAddTraits(.isHeader)
                    Text(model.summary).font(.custom("Optima-Regular", size: 20, relativeTo: .title3)).lineSpacing(3).frame(maxWidth: 260, alignment: .leading).fixedSize(horizontal: false, vertical: true)
                }
                .padding(.leading, 24 + safe.leading).padding(.top, safe.top + 14)
                Button("Back to the week") { model.backToWeek() }.buttonStyle(Wide())
                    .frame(maxWidth: 460).padding(.horizontal, 20).padding(.bottom, max(safe.bottom, 16) + 4).frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .bottom)
            }
            .frame(width: size.width, height: size.height).ignoresSafeArea()
        }
        .dynamicTypeSize(...DynamicTypeSize.xxLarge)
    }
}

// MARK: Log

private struct LogPage: View {
    var model: Model
    var body: some View {
        ScrollView {
            LazyVStack(alignment: .leading, spacing: 0) {
                Text("Practice log").font(.title(48)).accessibilityAddTraits(.isHeader)
                Text(model.log.isEmpty ? "Poses you hold will be listed here." : lastSevenDays(model.log)).font(.custom("Optima-Regular", size: 21, relativeTo: .title3)).padding(.top, 8)
                ForEach(model.logByDay, id: \.day) { day, rows in
                    Text(day).font(.title(25)).padding(.top, 28).padding(.bottom, 8).accessibilityAddTraits(.isHeader)
                    ForEach(Array(rows.enumerated()), id: \.offset) { _, row in
                        HStack(spacing: 14) {
                            Group { if let picture = drawing(model.library?.poses.first { $0.value.name == row.displayName }?.key) { Image(picture: picture).resizable().scaledToFit() } else { Color.clear } }.frame(width: 56, height: 48).accessibilityHidden(true)
                            VStack(alignment: .leading, spacing: 2) { Text(row.title).font(.body.weight(.medium)); Text(row.said).font(.subheadline).foregroundStyle(SunfoldColor.ink2) }
                        }
                        .frame(maxWidth: .infinity, minHeight: 64, alignment: .leading).overlay(alignment: .top) { Rectangle().fill(SunfoldColor.line).frame(height: 1) }.accessibilityElement(children: .combine)
                    }
                }
            }
            .padding(24).padding(.top, -12)
        }
        .background(SunfoldColor.bg)
    }
}

// MARK: Parts

/// A round control floating over the scene, in the system's own glass.
private struct GlassButton: View {
    var icon: String, label: String, size = 60.0, action: () -> Void
    var body: some View {
        Button(action: action) { Image(systemName: icon).font(.system(size: size * 0.36, weight: .medium)).frame(width: size, height: size).contentShape(.circle) }
            .buttonStyle(.plain).floatingGlass(in: .circle, interactive: true).accessibilityLabel(label)
    }
}

private struct Wide: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label.font(.headline).frame(maxWidth: .infinity, minHeight: 54).foregroundStyle(SunfoldColor.onButton).background(SunfoldColor.button, in: .capsule).contentShape(.capsule)
            .scaleEffect(configuration.isPressed ? 0.98 : 1)
    }
}
