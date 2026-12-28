import Core
import SwiftUI

/// Text sizes of the phone and the Mac, whose own standard sizes are far apart.
private extension Font {
    #if os(iOS)
    static let said = Font.body, aside = Font.subheadline
    #else
    static let said = Font.system(size: 15), aside = Font.system(size: 13)
    #endif
}

enum Step: Int, CaseIterable { case welcome, goal, experience, about, reminder, sign, plan }

/// The first meeting, and later the place to change one answer. The sun climbs with every answer.
struct GettingStarted: View {
    var model: Model
    /// The one answer to change, or nil for the whole meeting.
    var only: Step?
    @State private var step = Step.welcome
    @State private var answers = Profile()
    @State private var refused = false
    @State private var asking = false
    @Environment(\.colorScheme) private var scheme
    @Environment(\.accessibilityReduceMotion) private var still
    private let words = Questions.all

    var body: some View {
        ZStack {
            GeometryReader { space in scene(space.size) }.ignoresSafeArea()
            GeometryReader { space in
                let wide = space.size.width > space.size.height, low = wide && space.size.height < 500
                ScrollView {
                    Group {
                        if low {        // a phone on its side: question, instructor, answers
                            HStack(alignment: .top, spacing: 0) {
                                heading(34).frame(width: space.size.width * 0.34, alignment: .leading)
                                Spacer(minLength: 0)
                                panel.frame(width: space.size.width * 0.46).frame(minHeight: space.size.height - 20)
                            }
                            .padding(.horizontal, 12).padding(.vertical, 10)
                        } else {
                            VStack(alignment: .leading, spacing: 0) {
                                heading(wide ? 46 : 38)
                                if wide { Spacer().frame(height: 22) } else { Spacer(minLength: step == .welcome ? 300 : 170) }
                                panel
                            }
                            .frame(maxWidth: wide ? 440 : 560, alignment: .leading)
                            .padding(.horizontal, wide ? 64 : 16).padding(.top, wide ? min(space.size.height * 0.11, 84) : 4).padding(.bottom, 12)
                        }
                    }
                    .frame(maxWidth: .infinity, minHeight: space.size.height, alignment: wide ? .topLeading : .top)
                }
                .scrollBounceBehavior(.basedOnSize).scrollIndicators(.hidden)
            }
        }
        .foregroundStyle(SunfoldColor.ink)
        .animation(still ? .easeInOut(duration: 0.15) : .spring(duration: 0.8, bounce: 0.05), value: step)
        .onAppear { if let saved = model.profile { answers = saved }; if let only { step = only } }
    }

    // MARK: The scene

    private func scene(_ size: CGSize) -> some View {
        let wide = size.width > size.height, i = Double(step.rawValue), part = i / 6
        let tone = Sky.name(day: step.rawValue, dark: scheme == .dark)
        let k = wide ? Ground.scale(size) : min(size.width / 540, size.height / 1150), view = size.width / k
        let camera = min(120 + i * 180, max(Ground.end - view, 0)), d = wide ? 110.0 : 96
        return ZStack(alignment: .topLeading) {
            SkyView(tone: tone).id(tone).transition(.opacity)
            SkySun(tone: tone, d: d).position(x: size.width * (wide ? 0.56 + part * 0.3 : 0.2 + part * 0.62), y: size.height * ((wide ? 0.5 : 0.44) - part * (wide ? 0.32 : 0.28)))
            Hills(tone: tone, camera: camera, size: size, figure: Standing(name: "welcome-v2", x: camera + view * (wide ? (size.height < 500 ? 0.44 : 0.74) : 0.76), height: 452, waist: 0.36, shadow: 1.5, drop: -4, k: k),
                  zoom: k, lift: wide ? 0 : size.height * (step == .welcome ? 0.16 : 0.3))
        }
        .frame(width: size.width, height: size.height).clipped().accessibilityHidden(true)
    }

    /// The old words leave before the new ones arrive, so they never lie on each other.
    private static let turn = AnyTransition.asymmetric(insertion: .opacity.animation(.easeIn(duration: 0.25).delay(0.2)), removal: .opacity.animation(.easeOut(duration: 0.16)))

    // MARK: Words

    private var title: String {
        switch step {
        case .welcome: words.welcome.title
        case .goal: words.goal.title
        case .experience: words.experience.title
        case .about: words.about.title
        case .reminder: words.reminder.title
        case .sign: words.sign.title
        case .plan: answers.name.isEmpty ? words.plan.title : "\(words.plan.title), \(answers.name)"
        }
    }
    private var text: String {
        switch step {
        case .welcome: words.welcome.text ?? ""
        case .goal: words.goal.text ?? ""
        case .experience: words.experience.text ?? ""
        case .about: words.about.text
        case .reminder: words.reminder.text ?? ""
        case .sign: words.sign.text ?? ""
        case .plan: model.planned(answers)
        }
    }

    private func heading(_ size: Double) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            if step == .welcome { Text(AppInfo.sunfold).font(.title(22)).frame(height: 44) }
            else {
                Button { if only != nil { model.editing = nil } else { step = Step(rawValue: step.rawValue - 1)! } } label: { Label(only == nil ? "Back" : "Cancel", systemImage: "chevron.left").font(.aside.weight(.medium)).frame(minWidth: 44, minHeight: 44, alignment: .leading).contentShape(.rect) }
                    .buttonStyle(.plain).keyboardShortcut(.cancelAction)
            }
            Text(title).font(.title(size)).lineSpacing(-4).fixedSize(horizontal: false, vertical: true).accessibilityAddTraits(.isHeader)
            if step != .plan { Text(text).font(.title(size > 40 ? 20 : 19)).fixedSize(horizontal: false, vertical: true).frame(maxWidth: step == .welcome ? .infinity : 200, alignment: .leading) }
        }
        .padding(.horizontal, 8).id(step).transition(Self.turn)
    }

    // MARK: Answers

    private var panel: some View {
        VStack(alignment: .leading, spacing: 0) {
            switch step {
            case .welcome: EmptyView()
            case .goal: list(words.goal, answers.goal) { answers.goal = $0.id }
            case .experience: list(words.experience, answers.experience) { answers.experience = $0.id }
            case .about: about
            case .reminder: reminder
            case .sign: sign
            case .plan:
                Text(text).font(.title(21)).lineSpacing(3).fixedSize(horizontal: false, vertical: true).padding(.horizontal, 8).padding(.top, 10)
                Text(words.plan.care ?? "").font(.aside).foregroundStyle(SunfoldColor.ink2).fixedSize(horizontal: false, vertical: true).padding(.horizontal, 8).padding(.vertical, 14)
            }
            Button { next() } label: { Text(button).font(.system(size: 17, weight: .semibold)).frame(maxWidth: .infinity, minHeight: 54).foregroundStyle(SunfoldColor.onButton).background(SunfoldColor.button, in: .capsule).contentShape(.capsule) }
                .buttonStyle(.plain).keyboardShortcut(.defaultAction).disabled(!ready || asking).opacity(ready ? 1 : 0.75).padding(.top, step == .welcome ? 0 : 12)
        }
        .id(step).transition(Self.turn)
        .padding(step == .welcome ? 0 : 14)
        .background(step == .welcome ? .clear : SunfoldColor.card, in: .rect(cornerRadius: 30))
    }

    private func list(_ page: Questions.Page, _ chosen: String?, pick: @escaping (Questions.Option) -> Void) -> some View {
        ForEach(page.options ?? [], id: \.id) { option in row(option.title, option.text, on: chosen == option.id) { pick(option) } }
    }

    private func row(_ title: String, _ text: String?, on: Bool, pick: @escaping () -> Void) -> some View {
        Button(action: pick) {
            HStack(spacing: 12) {
                VStack(alignment: .leading, spacing: 2) { Text(title).font(.said.weight(.medium)); if let text { Text(text).font(.aside).foregroundStyle(SunfoldColor.ink2) } }
                Spacer(minLength: 0)
                Image(systemName: on ? "checkmark.circle.fill" : "circle").font(.title3).foregroundStyle(on ? SunfoldColor.ember : SunfoldColor.ink2)
            }
            .padding(.horizontal, 14).padding(.vertical, 8).frame(minHeight: 56).background(on ? SunfoldColor.tone : .clear, in: .rect(cornerRadius: 18)).contentShape(.rect)
        }
        .buttonStyle(.plain).accessibilityAddTraits(on ? .isSelected : [])
    }

    private var about: some View {
        VStack(alignment: .leading, spacing: 18) {
            choice(words.about.age, $answers.age)
            choice(words.about.gender, $answers.gender)
        }.padding(8)
    }
    private func choice(_ choice: Questions.Choice, _ value: Binding<String?>) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            Text(choice.title).font(.said.weight(.semibold))
            Flow {
                ForEach(choice.options, id: \.self) { option in
                    let on = value.wrappedValue == option
                    Button(option) { value.wrappedValue = on ? nil : option }.buttonStyle(.plain).font(.said.weight(on ? .semibold : .regular)).padding(.horizontal, 14).frame(minHeight: 44)
                        .background(on ? SunfoldColor.button : SunfoldColor.tone, in: .capsule).foregroundStyle(on ? SunfoldColor.onButton : SunfoldColor.ink).contentShape(.capsule).accessibilityAddTraits(on ? .isSelected : [])
                }
            }
        }
    }

    @ViewBuilder private var reminder: some View {
        let options = words.reminder.options ?? [], chosen = answers.reminder
        let near = chosen.flatMap { at in options.filter { $0.minutes != nil }.min { abs($0.minutes! - at) < abs($1.minutes! - at) }?.id }
        ForEach(options, id: \.id) { option in
            let on = option.minutes == nil ? chosen == nil : near == option.id
            row(option.title, option.minutes.map { clock(on ? chosen! : $0) }, on: on) { answers.reminder = option.minutes; refused = false }
        }
        if let chosen {
            DatePicker("Exact time", selection: Binding { Calendar.current.date(bySettingHour: chosen / 60, minute: chosen % 60, second: 0, of: .now)! } set: {
                let at = Calendar.current.dateComponents([.hour, .minute], from: $0); answers.reminder = at.hour! * 60 + at.minute!
            }, displayedComponents: .hourAndMinute).padding(.horizontal, 14).frame(minHeight: 52)
        }
        if refused { Text(words.reminder.refused ?? "").font(.aside).fixedSize(horizontal: false, vertical: true).padding(.horizontal, 14).padding(.vertical, 6) }
    }

    private var sign: some View {
        VStack(alignment: .leading, spacing: 10) {
            field(words.sign.name ?? "", $answers.name)
            if answers.mayGiveEmail {
                field(words.sign.email ?? "", $answers.email)
                if !answers.emailLooksRight { Text(words.sign.wrong ?? "").font(.aside).foregroundStyle(SunfoldColor.ember).padding(.horizontal, 8) }
            }
        }
    }
    private func field(_ label: String, _ value: Binding<String>) -> some View {
        let email = label == words.sign.email
        return TextField("", text: value, prompt: Text(label).foregroundStyle(SunfoldColor.ink2)).textFieldStyle(.plain).font(.said).padding(.horizontal, 16).frame(minHeight: 54)
            .background(SunfoldColor.tone, in: .rect(cornerRadius: 18)).accessibilityLabel(label).autocorrectionDisabled()
            #if os(iOS)
            .keyboardType(email ? .emailAddress : .default).textInputAutocapitalization(email ? .never : .words).textContentType(email ? .emailAddress : .givenName).submitLabel(.done)
            #else
            .textContentType(email ? .emailAddress : .name)
            #endif
    }

    // MARK: Moving on

    private var ready: Bool {
        switch step {
        case .goal: answers.goal != nil
        case .experience: answers.experience != nil
        case .sign: !tidy.name.isEmpty && (!tidy.mayGiveEmail || tidy.emailLooksRight)
        default: true
        }
    }
    private var button: String {
        if only != nil { return "Save" }
        return switch step {
        case .welcome: words.welcome.button ?? ""
        case .about where answers.age == nil && answers.gender == nil: "Skip"
        case .sign: words.sign.button ?? ""
        case .plan: words.plan.button ?? ""
        default: "Continue"
        }
    }
    private var tidy: Profile {
        var out = answers
        out.name = out.name.trimmingCharacters(in: .whitespaces); out.email = out.mayGiveEmail ? out.email.trimmingCharacters(in: .whitespaces) : ""
        return out
    }

    private func next() {
        if step == .reminder {
            asking = true
            Task {
                let allowed = await Reminder.set(answers.reminder, name: answers.name)
                asking = false
                if allowed || refused { if !allowed { answers.reminder = nil }; onward() } else { refused = true }
            }
        } else { onward() }
    }
    private func onward() {
        answers = tidy
        if only != nil || step == .plan { model.keep(answers); return }
        step = Step(rawValue: step.rawValue + 1)!
    }
}

/// Lays its children out like words in a paragraph.
private struct Flow: Layout {
    var gap = 8.0
    func sizeThatFits(proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) -> CGSize { place(subviews, proposal.width ?? .infinity).size }
    func placeSubviews(in bounds: CGRect, proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) {
        for (view, at) in zip(subviews, place(subviews, bounds.width).points) { view.place(at: CGPoint(x: bounds.minX + at.x, y: bounds.minY + at.y), proposal: .unspecified) }
    }
    private func place(_ views: Subviews, _ width: Double) -> (points: [CGPoint], size: CGSize) {
        var x = 0.0, y = 0.0, tall = 0.0, widest = 0.0, points: [CGPoint] = []
        for view in views {
            let size = view.sizeThatFits(.unspecified)
            if x > 0, x + size.width > width { x = 0; y += tall + gap; tall = 0 }
            points.append(CGPoint(x: x, y: y)); x += size.width + gap; tall = max(tall, size.height); widest = max(widest, x - gap)
        }
        return (points, CGSize(width: widest, height: y + tall))
    }
}

/// Everything the person told us, each line open to change.
struct ProfilePage: View {
    var model: Model
    @State private var deleting = false
    private let words = Questions.all

    var body: some View {
        if let profile = model.profile {
            ScrollView {
                VStack(alignment: .leading, spacing: 0) {
                    Text(profile.name).font(.title(52)).accessibilityAddTraits(.isHeader)
                    Text(profile.came.map { "You came \($0). " + lastSevenDays(model.log) } ?? lastSevenDays(model.log)).font(.custom("Optima-Regular", size: 21, relativeTo: .title3)).fixedSize(horizontal: false, vertical: true).padding(.top, 6).padding(.bottom, 26)
                    line("What brings you here", words.goal.options?.first { $0.id == profile.goal }?.title, .goal)
                    line("Experience", words.experience.options?.first { $0.id == profile.experience }?.title, .experience)
                    line("Daily reminder", profile.reminder.map(clock) ?? "Off", .reminder)
                    Toggle(isOn: Binding { model.voice } set: { model.voice = $0 }) { Text("Spoken guidance").font(.said.weight(.medium)).frame(maxWidth: .infinity, alignment: .leading) }.toggleStyle(.switch).tint(SunfoldColor.ember)
                        .frame(minHeight: 66).overlay(alignment: .top) { Rectangle().fill(SunfoldColor.line).frame(height: 1) }
                    line("Age and gender", [profile.age, profile.gender].compactMap { $0 }.joined(separator: ", "), .about)
                    line("Name and email", profile.email.isEmpty ? profile.name : profile.email, .sign)
                    #if os(macOS)
                    HStack(spacing: 12) {
                        VStack(alignment: .leading, spacing: 2) {
                            Text("Activation").font(.aside).foregroundStyle(SunfoldColor.ink2)
                            Text(model.license.state == .ended ? model.license.endedText : model.license.line).font(.said.weight(.medium)).fixedSize(horizontal: false, vertical: true)
                        }
                        Spacer(minLength: 0)
                        if model.license.state != .active { Button("Enter key") { model.license.asking = true }.buttonStyle(Chip(on: true)) }
                    }
                    .padding(.vertical, 10).frame(minHeight: 66).overlay(alignment: .top) { Rectangle().fill(SunfoldColor.line).frame(height: 1) }
                    #endif
                    Text(words.plan.care ?? "").font(.aside).foregroundStyle(SunfoldColor.ink2).fixedSize(horizontal: false, vertical: true).padding(.vertical, 18)
                    Button("Delete my profile") { deleting = true }.buttonStyle(.plain).font(.said.weight(.medium)).foregroundStyle(SunfoldColor.ember).frame(minHeight: 44).contentShape(.rect)
                }
                .frame(maxWidth: 620, alignment: .leading).padding(24).frame(maxWidth: .infinity, alignment: .leading)
            }
            .background(SunfoldColor.bg)
            .confirmationDialog("Delete your profile?", isPresented: $deleting, titleVisibility: .visible) {
                Button("Delete", role: .destructive) { model.forget() }
            } message: { Text("Your name, email, answers and reminder are removed from this device. Your practice log stays.") }
        }
    }

    private func line(_ title: String, _ value: String?, _ step: Step) -> some View {
        Button { model.editing = step } label: {
            HStack(spacing: 12) {
                VStack(alignment: .leading, spacing: 2) { Text(title).font(.aside).foregroundStyle(SunfoldColor.ink2); Text(value.flatMap { $0.isEmpty ? nil : $0 } ?? "Not given").font(.said.weight(.medium)) }
                Spacer(minLength: 0)
                Image(systemName: "chevron.right").font(.footnote.weight(.semibold)).foregroundStyle(SunfoldColor.ink2)
            }
            .frame(minHeight: 66).overlay(alignment: .top) { Rectangle().fill(SunfoldColor.line).frame(height: 1) }.contentShape(.rect)
        }
        .buttonStyle(.plain).accessibilityHint("Change")
    }
}
