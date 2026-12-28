import Core
import SwiftUI

extension Font {
    static func keel(_ size: CGFloat, _ weight: Font.Weight = .regular) -> Font { .system(size: size, weight: weight).width(.expanded) }
}

/// The scene: a horizon that tilts with the shoulders, the word standing on it and the figure rising behind it.
struct Horizon: View {
    var model: Model
    @Environment(\.accessibilityReduceMotion) private var still
    @Environment(\.colorScheme) private var scheme

    var body: some View {
        GeometryReader { space in
            let w = space.size.width, h = space.size.height
            let k = h / 790, x = w * 0.6, y = h - max(236, h * 0.306)
            let live = model.isLive, past = model.flagged != nil
            ZStack(alignment: .topLeading) {
                LinearGradient(colors: [KeelColor.sky, KeelColor.sky2], startPoint: .top, endPoint: .bottom)
                glow(radius: 330 * k)
                    .opacity(live ? (past ? 1 : 0.72) : 0.2)
                    .position(x: x + model.lean * 9, y: y - 192 * k + abs(model.lean) * 5)
                figure(k: k, live: live)
                    .position(x: x, y: y - 190 * k)
                ground(x: x, y: y, w: w, h: h)
                    .rotationEffect(.degrees(model.lean * 0.3), anchor: UnitPoint(x: x / w, y: y / h))
            }
            .animation(still ? nil : .interpolatingSpring(stiffness: 60, damping: 13), value: model.lean)
            .animation(still ? nil : .interpolatingSpring(stiffness: 60, damping: 13), value: model.headLean)
            .animation(still ? nil : .easeOut(duration: 0.35), value: model.word)
        }
        .accessibilityHidden(true)
    }

    private func glow(radius: CGFloat) -> some View {
        Circle()
            .fill(RadialGradient(stops: [.init(color: KeelColor.ember.opacity(scheme == .dark ? 0.95 : 0.75), location: 0),
                                         .init(color: KeelColor.gold.opacity(scheme == .dark ? 0.75 : 0.6), location: 0.42),
                                         .init(color: KeelColor.gold.opacity(scheme == .dark ? 0.2 : 0.3), location: 0.68),
                                         .init(color: KeelColor.gold.opacity(0), location: 1)], center: .center, startRadius: 0, endRadius: radius))
            .frame(width: radius * 2, height: radius * 2)
    }

    // The drawing is 400 x 580 units starting at y = 40. Pivots are the neck and the waist.
    private func figure(k: CGFloat, live: Bool) -> some View {
        ZStack {
            ZStack {
                bundledImage("portrait-body.png").resizable()
                bundledImage("portrait-contour.png").resizable().opacity(live ? min(abs(model.lean) / 8, 1) * 0.75 : 0)
                if live { Measure(from: CGPoint(x: 62, y: 424), to: CGPoint(x: 338, y: 424), scale: k) }
            }
            .rotationEffect(.degrees(model.lean * 0.9), anchor: UnitPoint(x: 0.5, y: 396 / 580))
            ZStack {
                bundledImage("portrait-head.png").resizable()
                if live { Measure(from: CGPoint(x: 106, y: 240), to: CGPoint(x: 294, y: 240), scale: k) }
            }
            .rotationEffect(.degrees(model.headLean * 0.8), anchor: UnitPoint(x: 0.5, y: 340 / 580))
        }
        .frame(width: 400 * k, height: 580 * k)
        .offset(y: 24 * k)
        .opacity(model.phase == .watching && !live ? 0.35 : 1)
        .saturation(live || model.phase == .welcome || model.phase == .calibrating ? 1 : 0.55)
    }

    private func ground(x: CGFloat, y: CGFloat, w: CGFloat, h: CGFloat) -> some View {
        ZStack(alignment: .topLeading) {
            Rectangle().fill(KeelColor.ground).frame(width: w * 1.6, height: h).offset(x: -w * 0.3, y: y)
            Canvas { context, _ in
                for i in -60...60 where i != 0 {
                    let tx = x + CGFloat(i) * 22, tall = i % 5 == 0
                    guard abs(tx - x) > 206 * h / 790 else { continue }
                    context.stroke(Path { $0.move(to: CGPoint(x: tx, y: y - 2)); $0.addLine(to: CGPoint(x: tx, y: y - (tall ? 19 : 10))) }, with: .color(KeelColor.ink.opacity(0.42)))
                }
            }
            Rectangle().fill(KeelColor.ember).frame(width: w * 1.6, height: 2.5).offset(x: -w * 0.3, y: y - 1)
            Text(model.word)
                .font(.keel(min(148, w * 0.098) * (model.word.count > 7 ? 0.56 : model.phase == .welcome ? 0.86 : 1), .medium))     // the app name is longer and has a descender
                .kerning(-3)
                .foregroundStyle(KeelColor.ink)
                .fixedSize()
                .contentTransition(.opacity)
                .frame(height: 10, alignment: .bottomLeading)
                .offset(x: 44, y: y - (model.word.count > 7 || model.phase == .welcome ? 14 : 2) )
        }
    }
}

/// A line between the two points the engine measured, drawn on the figure.
private struct Measure: View {
    let from: CGPoint, to: CGPoint, scale: CGFloat
    var body: some View {
        Canvas { context, _ in
            let a = CGPoint(x: from.x * scale, y: (from.y - 40) * scale), b = CGPoint(x: to.x * scale, y: (to.y - 40) * scale)
            context.stroke(Path { $0.move(to: a); $0.addLine(to: b) }, with: .color(.white), lineWidth: 2.2)
            for p in [a, b] {
                let dot = Path(ellipseIn: CGRect(x: p.x - 5.5, y: p.y - 5.5, width: 11, height: 11))
                context.fill(dot, with: .color(.black)); context.stroke(dot, with: .color(.white), lineWidth: 2.2)
            }
        }
    }
}

/// When each part was past its limit, drawn along the session.
struct Lanes: View {
    var segments: [Segment], start: Double?, end: Double?
    var parts = Part.allCases
    var body: some View {
        VStack(spacing: 11) {
            ForEach(parts) { part in
                HStack(spacing: 12) {
                    Text(part.name).font(.system(size: 13)).frame(width: 70, alignment: .leading)
                    Canvas { context, size in
                        let own = segments.filter { $0.check == part.rawValue }
                        let mid = size.height / 2
                        func line(_ a: CGFloat, _ b: CGFloat) -> Path { Path { $0.move(to: CGPoint(x: a, y: mid)); $0.addLine(to: CGPoint(x: b, y: mid)) } }
                        guard let start, let end, end > start, own.contains(where: { $0.state != "unavailable" }) else {
                            context.stroke(line(2, size.width - 2), with: .color(KeelColor.onGround2.opacity(0.55)), style: StrokeStyle(lineWidth: 2, lineCap: .round, dash: [1, 6]))
                            return
                        }
                        let place = { (t: Double) in 7 + CGFloat((t - start) / (end - start)) * (size.width - 14) }
                        for s in own where s.state != "unavailable" { context.stroke(line(place(s.start), place(s.end)), with: .color(KeelColor.onGround.opacity(0.36)), style: StrokeStyle(lineWidth: 3, lineCap: .round)) }
                        for s in own where s.state == "drifting" { context.stroke(line(place(s.start), max(place(s.end), place(s.start) + 1)), with: .color(KeelColor.drift), style: StrokeStyle(lineWidth: 12, lineCap: .round)) }
                    }
                    .frame(height: 16)
                }
                .accessibilityElement()
                .accessibilityLabel(part.name)
                .accessibilityValue(summary(part))
            }
            if let start, let end {
                HStack { Text(clock(start)); Spacer(); Text(clock(end)) }.font(.system(size: 13)).padding(.leading, 82)
            }
        }
        .foregroundStyle(KeelColor.onGround2)
    }
    private func summary(_ part: Part) -> String {
        let drift = segments.filter { $0.check == part.rawValue && $0.state == "drifting" }
        return drift.isEmpty ? "No long drift" : "Past the limit \(drift.count) times, \(spell(drift.reduce(0) { $0 + $1.end - $1.start })) in all"
    }
    private func clock(_ t: Double) -> String { Date(timeIntervalSince1970: t).formatted(date: .omitted, time: .shortened) }
}
