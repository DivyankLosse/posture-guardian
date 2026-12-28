import Core
import SwiftUI

@main
struct KeelApp: App {
    @NSApplicationDelegateAdaptor(Delegate.self) private var delegate
    @State private var model = Model()

    var body: some Scene {
        Window(AppInfo.keel, id: "main") {
            MainWindow(model: model).onAppear { delegate.attach(model) }.modifier(Opener(delegate: delegate))
        }
        .windowStyle(.hiddenTitleBar)
        .defaultSize(width: 1240, height: 790)
        .commands {
            CommandGroup(replacing: .newItem) {}
            CommandMenu("Session") {
                Button(model.phase == .paused ? "Resume" : "Pause") { model.togglePause() }.keyboardShortcut("p", modifiers: [.command, .shift]).disabled(!model.canPause)
                Button("Teach \(AppInfo.keel) Your Usual Position") { model.recalibrate() }.keyboardShortcut("r").disabled(!model.canPause)
                Button("End Session") { model.end() }.keyboardShortcut("e").disabled(!model.canPause)
                Divider()
                ForEach(Array(Model.Tab.allCases.enumerated()), id: \.element) { i, tab in
                    Button(tab.rawValue) { model.tab = tab }.keyboardShortcut(KeyEquivalent(Character("\(i + 1)")))
                }
            }
        }
        MenuBarExtra {
            Text(model.word)
            if model.canPause { Button(model.phase == .paused ? "Resume" : "Pause") { model.togglePause() } }
            Toggle("Widget While Minimized", isOn: $model.widgetWanted)
            Button("Open \(AppInfo.keel)") { delegate.showMain() }
            Divider()
            Button("Quit \(AppInfo.keel)") { NSApp.terminate(nil) }
        } label: {
            Image(systemName: model.flagged != nil ? "circle.lefthalf.filled.inverse" : "circle.bottomhalf.filled").accessibilityLabel("\(AppInfo.keel), \(model.word)")
        }
    }
}

/// Lets the menu bar and the widget reopen the main window after it has been closed.
private struct Opener: ViewModifier {
    let delegate: Delegate
    @Environment(\.openWindow) private var openWindow
    func body(content: Content) -> some View { content.onAppear { delegate.open = { openWindow(id: "main") } } }
}

@MainActor
final class Delegate: NSObject, NSApplicationDelegate {
    var open: (() -> Void)?
    private var model: Model?
    private var widget: WidgetPanel?

    func attach(_ model: Model) {
        guard self.model == nil else { return }
        self.model = model
        model.onWidgetChange = { [weak self] in self?.updateWidget() }
        let changes = [NSWindow.didMiniaturizeNotification, NSWindow.didDeminiaturizeNotification, NSWindow.willCloseNotification, NSWindow.didBecomeKeyNotification,
                       NSWindow.didChangeOcclusionStateNotification, NSApplication.didHideNotification, NSApplication.didUnhideNotification]
        for name in changes {
            NotificationCenter.default.addObserver(forName: name, object: nil, queue: .main) { [weak self] _ in
                Task { @MainActor in self?.updateWidget() }      // a moment later, once a closing window is gone
            }
        }
        updateWidget()
    }

    private var main: NSWindow? { NSApp.windows.first { $0.identifier?.rawValue.hasPrefix("main") == true } }

    /// The widget stands in for the main window, so only one of them is on screen.
    private func updateWidget() {
        guard let model else { return }
        if main?.isVisible == true, !NSApp.isHidden {
            if model.widgetAway { model.widgetAway = false }
            widget?.orderOut(nil)
            return
        }
        if model.widgetWanted, widget == nil { widget = WidgetPanel(model: model) { [weak self] in self?.showMain() } }
        model.widgetWanted ? widget?.orderFrontRegardless() : widget?.orderOut(nil)
    }

    func showMain() {
        NSApp.unhide(nil)
        if let main, main.isMiniaturized { main.deminiaturize(nil) } else { open?() }
        NSApp.activate()
    }
    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { false }
    func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows: Bool) -> Bool { showMain(); return false }    // the widget counts as a visible window
    func applicationWillTerminate(_ notification: Notification) { model?.quit() }
}
