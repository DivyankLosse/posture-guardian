import SwiftUI

public extension Color {
    static func adaptive(_ light: UInt32, _ dark: UInt32) -> Color {
        #if os(macOS)
        func make(_ v: UInt32) -> NSColor {
            NSColor(srgbRed: CGFloat(v >> 24 & 255) / 255, green: CGFloat(v >> 16 & 255) / 255, blue: CGFloat(v >> 8 & 255) / 255, alpha: CGFloat(v & 255) / 255)
        }
        return Color(nsColor: NSColor(name: nil) { $0.bestMatch(from: [.aqua, .darkAqua]) == .darkAqua ? make(dark) : make(light) })
        #else
        func make(_ v: UInt32) -> UIColor {
            UIColor(red: CGFloat(v >> 24 & 255) / 255, green: CGFloat(v >> 16 & 255) / 255, blue: CGFloat(v >> 8 & 255) / 255, alpha: CGFloat(v & 255) / 255)
        }
        return Color(uiColor: UIColor { $0.userInterfaceStyle == .dark ? make(dark) : make(light) })
        #endif
    }
}

public extension View {
    /// Liquid Glass on macOS 26 and iOS 26 and later, the system material before that. Only for controls that float.
    @ViewBuilder func floatingGlass<S: Shape>(in shape: S, interactive: Bool = false) -> some View {
        if #available(macOS 26, iOS 26, *) {
            glassEffect(interactive ? .regular.interactive() : .regular, in: shape)
        } else {
            background(.regularMaterial, in: shape)
        }
    }

    /// Marks a run that uses pictures in place of the camera, so it is never mistaken for the real thing.
    @ViewBuilder func testFeedTag(_ on: Bool) -> some View {
        overlay(alignment: .bottom) {
            if on { Text("Test pictures, not your camera").font(.caption.weight(.semibold)).padding(.horizontal, 8).padding(.vertical, 4).background(.black.opacity(0.75), in: .rect(cornerRadius: 5)).foregroundStyle(.white).padding(10) }
        }
    }
}

#if os(macOS)
public typealias AppPicture = NSImage
#else
public typealias AppPicture = UIImage
#endif
public extension Image {
    init(picture: AppPicture) {
        #if os(macOS)
        self.init(nsImage: picture)
        #else
        self.init(uiImage: picture)
        #endif
    }
}

private let images: NSCache<NSString, AppPicture> = { let c = NSCache<NSString, AppPicture>(); c.countLimit = 40; return c }()

private func open(_ url: URL) -> AppPicture? {
    #if os(macOS)
    NSImage(contentsOf: url)
    #else
    // Opened fully now, so the first drawing does not stutter.
    UIImage(contentsOfFile: url.path)?.preparingForDisplay()
    #endif
}

/// A picture from the app bundle, or nil when the build leaves it out.
public func bundledPicture(_ name: String) -> AppPicture? {
    if let image = images.object(forKey: name as NSString) { return image }
    guard let image = Bundle.main.url(forResource: name, withExtension: nil).flatMap(open) else { return nil }
    images.setObject(image, forKey: name as NSString)
    return image
}

public func bundledImage(_ name: String) -> Image { Image(picture: bundledPicture(name) ?? AppPicture()) }

/// Whether decoration may move: the window or app is in use and the person has not asked for less motion.
public struct Motion: DynamicProperty {
    @Environment(\.accessibilityReduceMotion) private var still
    #if os(macOS)
    @Environment(\.controlActiveState) private var state
    public var allowed: Bool { !still && state != .inactive }
    #else
    @Environment(\.scenePhase) private var state
    public var allowed: Bool { !still && state == .active }
    #endif
    public init() {}
}

public extension JSONDecoder {
    static let engine: JSONDecoder = { let d = JSONDecoder(); d.keyDecodingStrategy = .convertFromSnakeCase; return d }()
}

/// "1 h 24 min", "3 min", "40 s"
public func spell(_ seconds: Double) -> String {
    let s = Int(seconds.rounded())
    if s < 60 { return "\(s) s" }
    if s < 3600 { return "\(s / 60) min" }
    return s % 3600 < 60 ? "\(s / 3600) h" : "\(s / 3600) h \(s % 3600 / 60) min"
}
