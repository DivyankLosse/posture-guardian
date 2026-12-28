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
            Toggle("Floating Widget", isOn: $model.widgetOn)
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
        updateWidget()
    }

    private func updateWidget() {
        guard let model else { return }
        if model.widgetOn, widget == nil { widget = WidgetPanel(model: model) { [weak self] in self?.showMain() } }
        model.widgetOn ? widget?.orderFrontRegardless() : widget?.orderOut(nil)
    }

    func showMain() { open?(); NSApp.activate() }
    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { false }
    func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows: Bool) -> Bool { if !hasVisibleWindows { open?() }; return true }
    func applicationWillTerminate(_ notification: Notification) { model?.quit() }
}
