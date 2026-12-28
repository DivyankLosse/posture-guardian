import Core
import SwiftUI

/// Floats above other windows without taking the keyboard from them.
final class WidgetPanel: NSPanel {
    private var home = NSPoint.zero      // top-left of the closed dial
    private var grab: (pointer: NSPoint, corner: NSPoint)?
    private var opened = NSPoint.zero    // where the open widget was placed, to tell if the person then moved it

    init(model: Model, openMain: @escaping () -> Void) {
        super.init(contentRect: NSRect(x: 0, y: 0, width: 84, height: 84), styleMask: [.borderless, .nonactivatingPanel], backing: .buffered, defer: false)
        isFloatingPanel = true
        level = .floating
        collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary]
        isOpaque = false
        backgroundColor = .clear
        hasShadow = false
        hidesOnDeactivate = false
        canHide = false      // it takes over when the app is hidden
        title = "\(AppInfo.keel) widget"
        contentView = NSHostingView(rootView: Widget(model: model, resize: { [weak self] in self?.resize(open: $0) }, drag: { [weak self] in self?.drag(ended: $0) }, openMain: openMain))
        let saved = UserDefaults.standard.string(forKey: "widgetHome").map(NSPointFromString)
        if let saved, NSScreen.screens.contains(where: { $0.visibleFrame.contains(NSPoint(x: saved.x + 46, y: saved.y - 46)) }) { home = saved }
        else if let area = NSScreen.main?.visibleFrame { home = NSPoint(x: area.maxX - 110, y: area.maxY - 18) }
        setFrame(NSRect(x: home.x, y: home.y - 92, width: 92, height: 92), display: false)
        NotificationCenter.default.addObserver(forName: NSWindow.didMoveNotification, object: self, queue: .main) { [weak self] _ in
            MainActor.assumeIsolated { if let self, self.frame.width < 100 { self.remember() } }
        }
    }
    override var canBecomeKey: Bool { true }

    /// Opens wherever there is room and returns the dial to its place, unless it was dragged while open.
    private func resize(open: Bool) {
        let size = open ? NSSize(width: 340, height: 166) : NSSize(width: 92, height: 92)
        let area = screen?.visibleFrame ?? frame
        let top = open || frame.origin == opened ? home : NSPoint(x: frame.minX, y: frame.maxY)
        let origin = NSPoint(x: min(max(top.x, area.minX + 4), area.maxX - size.width - 4), y: min(max(top.y - size.height, area.minY + 4), area.maxY - size.height - 4))
        setFrame(NSRect(origin: origin, size: size), display: true)
        if open { opened = origin } else { remember() }
    }

    /// Follows the pointer on the screen: the gesture's own distances are measured in the window that is moving.
    private func drag(ended: Bool) {
        let pointer = NSEvent.mouseLocation
        if grab == nil { grab = (pointer, frame.origin) }
        guard let grab else { return }
        setFrameOrigin(NSPoint(x: grab.corner.x + pointer.x - grab.pointer.x, y: grab.corner.y + pointer.y - grab.pointer.y))
        if ended { self.grab = nil }
    }

    private func remember() {
        home = NSPoint(x: frame.minX, y: frame.maxY)
        UserDefaults.standard.set(NSStringFromPoint(home), forKey: "widgetHome")
    }
}

private struct Widget: View {
    var model: Model, resize: (Bool) -> Void, drag: (Bool) -> Void, openMain: () -> Void
    @State private var open = false
    @Environment(\.accessibilityReduceMotion) private var still

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            HStack(spacing: 12) {
                Button(action: toggle) { Dial(lean: model.lean, live: model.isLive).frame(width: 64, height: 64) }
                    .buttonStyle(.plain).accessibilityLabel("\(model.word). \(open ? "Close" : "Open") controls")
                if open {
                    VStack(alignment: .leading, spacing: 2) {
                        Text(model.word).font(.keel(24, .medium)).kerning(-0.5).lineLimit(1).minimumScaleFactor(0.7)
                        Text(model.widgetLine).font(.system(size: 13)).foregroundStyle(KeelColor.ink2)
                    }
                    Spacer(minLength: 0)
                    HStack(spacing: 4) { away; off }.frame(maxHeight: .infinity, alignment: .top)
                }
            }
            if open {
                HStack(spacing: 8) {
                    if model.canPause { Button(model.phase == .paused ? "Resume" : "Pause") { model.togglePause() }.buttonStyle(Wide(filled: true)) }
                    Button("Open \(AppInfo.keel)") { openMain(); toggle() }.buttonStyle(Wide(filled: !model.canPause))
                }
            }
        }
        .foregroundStyle(KeelColor.ink)
        .padding(open ? 14 : 8)
        .frame(width: open ? 332 : 80, height: open ? 158 : 80, alignment: .topLeading)
        .background(open ? KeelColor.panel.opacity(0.9) : .clear, in: .rect(cornerRadius: open ? 30 : 40))
        .floatingGlass(in: .rect(cornerRadius: open ? 30 : 40), interactive: true)
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .overlay(alignment: .topLeading) { if !open { off } }
        .overlay(alignment: .topTrailing) { if !open { away } }
        .highPriorityGesture(DragGesture(minimumDistance: 3).onChanged { _ in drag(false) }.onEnded { _ in drag(true) })
        .onExitCommand { if open { toggle() } }
        .contextMenu { Button("Open \(AppInfo.keel)", action: openMain); Button("Put Away Until Next Time", action: putAway); Button("Turn Widget Off", action: turnOff) }
    }
    private var away: some View { Button(action: putAway) { Image(systemName: "minus") }.buttonStyle(Corner()).help("Put away into the menu bar").accessibilityLabel("Put the widget away into the menu bar") }
    private var off: some View { Button(action: turnOff) { Image(systemName: "xmark") }.buttonStyle(Corner()).help("Turn the widget off. Settings brings it back.").accessibilityLabel("Turn the widget off") }
    private func putAway() { if open { toggle() }; model.widgetAway = true }
    private func turnOff() { if open { toggle() }; model.widgetOn = false }
    private func toggle() {
        if !open { resize(true) }
        withAnimation(still ? nil : .spring(duration: 0.4, bounce: 0.12)) { open.toggle() } completion: { if !open { resize(false) } }
    }
}

/// The horizon in miniature: ground, sun and the same tilt, exaggerated so it reads at this size.
struct Dial: View {
    var lean: Double, live: Bool
    @Environment(\.accessibilityReduceMotion) private var still
    var body: some View {
        ZStack {
            Circle().fill(KeelColor.sky)
            Circle().fill(KeelColor.ember).frame(width: 27).offset(x: 3 + lean * 0.5, y: 0).opacity(live ? 1 : 0.2)
            Rectangle().fill(KeelColor.ground).frame(width: 120, height: 60).offset(y: 32).rotationEffect(.degrees(lean * 1.5))
        }
        .clipShape(.circle)
        .overlay { Circle().strokeBorder(KeelColor.ink.opacity(0.35), lineWidth: 1) }
        .animation(still ? nil : .interpolatingSpring(stiffness: 60, damping: 13), value: lean)
    }
}

private struct Corner: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label.font(.system(size: 10, weight: .bold)).frame(width: 24, height: 24)
            .foregroundStyle(KeelColor.ink).background(KeelColor.panel, in: .circle).overlay { Circle().strokeBorder(KeelColor.ink.opacity(0.25), lineWidth: 1) }
            .contentShape(.circle).opacity(configuration.isPressed ? 0.7 : 1)
    }
}

private struct Wide: ButtonStyle {
    var filled: Bool
    func makeBody(configuration: Configuration) -> some View {
        configuration.label.font(.system(size: 14, weight: .semibold)).frame(maxWidth: .infinity).frame(height: 40)
            .foregroundStyle(filled ? KeelColor.sky : KeelColor.ink).background(filled ? KeelColor.ink : KeelColor.ink.opacity(0.1), in: .rect(cornerRadius: 16))
            .opacity(configuration.isPressed ? 0.7 : 1)
    }
}
