import Core
import SwiftUI

/// Colours of the sky for each of the seven days and for night, taken from the drawing itself.
enum Sky {
    struct Tone: Decodable { var sk1, sk2, sk3, sun, glow, nearS, ground: String }
    static let tones: [String: Tone] = {
        guard let url = Bundle.main.url(forResource: "sky.json", withExtension: nil), let data = try? Data(contentsOf: url) else { return [:] }
        return (try? JSONDecoder().decode([String: Tone].self, from: data)) ?? [:]
    }()
    static func colour(_ hex: String?) -> Color {
        let n = Int(hex?.dropFirst() ?? "FFF3D6", radix: 16) ?? 0xFFF3D6
        return Color(.sRGB, red: Double(n >> 16 & 255) / 255, green: Double(n >> 8 & 255) / 255, blue: Double(n & 255) / 255)
    }
    static func name(day: Int, dark: Bool) -> String { dark ? "night" : "day\(min(max(day, 0), 6) + 1)" }
}

/// The shape of the path, in the drawing's own units (2900 wide, 790 high).
enum Ground {
    /// `end` is where the drawn path stops. The view never goes past it.
    static let width = 2900.0, end = 2740.0, stops = [330.0, 690, 1050, 1410, 1770, 2130, 2490]
    static func path(_ x: Double) -> Double { 604 + sin(x / 270 + 0.6) * 24 + sin(x / 121 + 2) * 6 + 92 + sin(x / 115) * 17 }
    /// How much the drawing is enlarged for a window, so that it always covers it.
    static func scale(_ size: CGSize) -> Double { max(size.height / 790, size.width / 1480) }
    static func stop(_ day: Int) -> Double { stops[min(max(day, 0), 6)] }
    static func camera(day: Int, _ size: CGSize) -> Double {
        let shown = size.width / scale(size)
        return min(max(stops[min(max(day, 0), 6)] - shown * 0.62, 0), end - shown)
    }
}

struct SkyView: View {
    var tone: String
    var body: some View {
        let t = Sky.tones[tone]
        LinearGradient(stops: [.init(color: Sky.colour(t?.sk1), location: 0), .init(color: Sky.colour(t?.sk2), location: 0.34), .init(color: Sky.colour(t?.sk3), location: 0.62)], startPoint: .top, endPoint: .bottom)
    }
}

/// Hills, path and plants. Each layer moves at its own speed, which gives the depth.
struct Hills<Figure: View>: View {
    var tone: String, camera: Double, size: CGSize
    var stops = false, done: [Int] = [], today: Int?, labels: [String] = []
    var pick: (Int) -> Void = { _ in }
    var figure: Figure
    /// Phones enlarge the drawing differently and lift it above their controls.
    var zoom: Double?, lift = 0.0

    private let layers: [(String, Double, CGRect)] = [
        ("far-hills", 0.22, CGRect(x: 0, y: 290, width: 1800, height: 350)), ("middle-hills", 0.4, CGRect(x: 0, y: 330, width: 2040, height: 390)),
        ("near-hills", 0.66, CGRect(x: 0, y: 340, width: 2400, height: 460)), ("path", 1, CGRect(x: 0, y: 320, width: 2900, height: 620)),
    ]

    var body: some View {
        let k = zoom ?? Ground.scale(size), top = size.height - 790 * k - lift
        ZStack(alignment: .topLeading) {
            ForEach([(180.0, 120.0, 1.0), (760, 190, 0.8), (1180, 100, 1.1)], id: \.0) { x, y, s in
                bundledImage("\(tone)-cloud.webp").resizable().frame(width: 260 * s * k, height: 40 * s * k).opacity(tone == "night" ? 0.16 : 0.5).offset(x: (x - camera * 0.12) * k, y: top + y * k)
            }
            ForEach(layers, id: \.0) { name, depth, box in
                // On a very wide, low screen a distant layer would end before the edge, so it is drawn wider.
                let view = size.width / k
                bundledImage("\(tone)-\(name).webp").resizable().interpolation(.high)
                    .frame(width: max(box.width, max(Ground.width - view, 0) * depth + view - box.minX) * k, height: box.height * k)
                    .offset(x: (box.minX - camera * depth) * k, y: top + box.minY * k)
            }
            .id(tone).transition(.opacity)
            // The drawing ends below the path; lifted, the same ground goes on to the edge of the screen.
            if lift > 0 { Sky.colour(Sky.tones[tone]?.ground).frame(width: size.width, height: max(0, size.height - top - 935 * k)).offset(y: top + 935 * k) }
            Group {
                if stops, let last = done.max() { Trail(to: Ground.stops[min(last, 6)]).stroke(SunfoldColor.stopDone, style: StrokeStyle(lineWidth: 9 * k, lineCap: .round)) }
                figure
            }
            .frame(width: Ground.width * k, height: 790 * k, alignment: .topLeading)
            .offset(x: -camera * k, y: top)
            ForEach(Array([(40.0, 1.1, 1.0), (1290, 1.05, 1), (1640, 1.05, -1), (2480, 1.1, 1), (3420, 1.1, -1)].enumerated()), id: \.offset) { i, plant in
                Plants(tone: tone, scale: k, size: plant.1, flip: plant.2, phase: Double(i)).offset(x: (plant.0 - camera * 1.35) * k, y: size.height + 60 * k)
            }
            // Last, so that no plant covers a name.
            if stops {
                ZStack(alignment: .topLeading) { ForEach(labels.indices.prefix(7), id: \.self) { stop($0, k) } }
                    .frame(width: Ground.width * k, height: 790 * k, alignment: .topLeading).offset(x: -camera * k, y: top)
            }
        }
        .frame(width: size.width, height: size.height, alignment: .topLeading)
        .clipped()
    }

    private func stop(_ i: Int, _ k: Double) -> some View {
        let k = max(k, 0.82), place = zoom ?? k
        let fill = done.contains(i) ? SunfoldColor.stopDone : i == today ? SunfoldColor.stopToday : SunfoldColor.stopLater
        return Button { pick(i) } label: {
            VStack(spacing: 4 * k) {
                ZStack {
                    Ellipse().fill(Sky.colour(Sky.tones[tone]?.nearS).opacity(0.55)).frame(width: 62 * k, height: 36 * k).offset(y: 5 * k)
                    Ellipse().fill(fill).frame(width: 60 * k, height: 34 * k)
                    Text("\(i + 1)").font(.system(size: 17 * k, weight: .semibold)).foregroundStyle(SunfoldColor.onStop)
                }
                Text(labels[i]).font(.system(size: 14 * k, weight: .semibold)).foregroundStyle(.white).shadow(color: .black.opacity(0.45), radius: 3, y: 1).fixedSize()
            }
            .frame(width: 130 * k, height: 84 * k, alignment: .top).contentShape(.rect)
        }
        .buttonStyle(.plain)
        .offset(x: Ground.stops[i] * place - 65 * k, y: Ground.path(Ground.stops[i]) * place - 17 * k)
        .accessibilityLabel("Day \(i + 1), \(labels[i])\(done.contains(i) ? ", done" : i == today ? ", next" : "")")
    }
}

private struct Trail: Shape {
    var to: Double
    var animatableData: Double { get { to } set { to = newValue } }
    func path(in rect: CGRect) -> Path {
        let k = rect.width / Ground.width
        return Path { p in
            p.move(to: CGPoint(x: 120 * k, y: Ground.path(120) * k))
            for x in stride(from: 136.0, through: max(to, 136), by: 16) { p.addLine(to: CGPoint(x: x * k, y: Ground.path(x) * k)) }
        }
    }
}

/// Leaves in front of the path. They sway only while the window is in use and motion is allowed.
private struct Plants: View {
    var tone: String, scale: Double, size: Double, flip: Double, phase: Double
    @State private var sway = false
    var motion = Motion()
    var body: some View {
        ZStack(alignment: .topLeading) {
            part("bloom", CGRect(x: -24, y: -104, width: 52, height: 112), at: CGPoint(x: -70, y: -44), 1.2, 2)
            part("frond", CGRect(x: -90, y: -290, width: 260, height: 310), at: .zero, size, 1.6)
            part("grass", CGRect(x: -80, y: -110, width: 160, height: 120), at: CGPoint(x: 90, y: -44), 1.1, 2.4)
        }
        .onAppear { restart() }
        .onChange(of: motion.allowed) { restart() }
        .accessibilityHidden(true)
    }
    private func restart() {
        let move = motion.allowed
        withAnimation(move ? .easeInOut(duration: 4.2 + phase * 0.5).repeatForever(autoreverses: true) : .linear(duration: 0)) { sway = move }
    }
    private func part(_ name: String, _ box: CGRect, at p: CGPoint, _ s: Double, _ angle: Double) -> some View {
        bundledImage("\(tone)-\(name).webp").resizable()
            .frame(width: box.width * s * scale, height: box.height * s * scale)
            .scaleEffect(x: name == "frond" ? flip : 1, anchor: UnitPoint(x: -box.minX / box.width, y: 1))
            .rotationEffect(.degrees(sway ? angle : -angle), anchor: UnitPoint(x: -box.minX / box.width, y: -box.minY / box.height))
            .offset(x: (p.x + box.minX * s) * scale, y: (p.y + box.minY * s) * scale)
    }
}

/// The instructor standing in the landscape. The upper body rises very slightly, like breathing.
struct Figure: View {
    var name: String, height: Double, waist: Double
    @State private var breathe = false
    var motion = Motion()
    var body: some View {
        if let picture = bundledPicture("concept-\(name).webp") {
            let w = height * picture.size.width / picture.size.height
            ZStack(alignment: .top) {
                Image(picture: picture).resizable().mask(alignment: .bottom) { Rectangle().frame(height: height * (1 - waist)) }
                Image(picture: picture).resizable().mask(alignment: .top) { Rectangle().frame(height: height * waist + 1) }
                    .scaleEffect(x: breathe ? 1.005 : 1, y: breathe ? 1.009 : 1, anchor: UnitPoint(x: 0.5, y: waist))
            }
            .frame(width: w, height: height)
            .onAppear { restart() }
            .onChange(of: motion.allowed) { restart() }
            .accessibilityHidden(true)
        }
    }
    private func restart() {
        let move = motion.allowed
        withAnimation(move ? .easeInOut(duration: 2.6).repeatForever(autoreverses: true) : .linear(duration: 0)) { breathe = move }
    }
}

struct ContactShadow: View {
    var body: some View {
        let dark = SunfoldColor.shade
        Ellipse().fill(.ellipticalGradient(colors: [dark.opacity(0.7), dark.opacity(0)]))
    }
}

struct SkySun: View {
    var tone: String, d: Double
    var body: some View {
        let glow = Sky.colour(Sky.tones[tone]?.glow)
        ZStack {
            Circle().fill(RadialGradient(colors: [glow.opacity(0.9), glow.opacity(0)], center: .center, startRadius: 0, endRadius: d * 2.6)).frame(width: d * 5.2, height: d * 5.2)
            Circle().fill(SunfoldColor.sunA).frame(width: d, height: d)
        }
        .accessibilityHidden(true)
    }
}

/// The instructor on the path, in the drawing's own units.
struct Standing: View {
    var name: String, x: Double, height: Double, waist: Double, shadow: Double, drop: Double, k: Double
    @Environment(\.colorScheme) private var scheme
    var body: some View {
        if let picture = bundledPicture("concept-\(name).webp") {
            let y = Ground.path(x) + drop, w = height * picture.size.width / picture.size.height
            ZStack(alignment: .topLeading) {
                ContactShadow().frame(width: w * shadow * 1.3 * k, height: 34 * k).offset(x: (x - w * shadow * 0.62) * k, y: (y - 21) * k)
                Figure(name: name, height: height * k, waist: waist).offset(x: (x - w / 2) * k, y: (y - height) * k).brightness(scheme == .dark ? -0.1 : 0)
            }
        }
    }
}
