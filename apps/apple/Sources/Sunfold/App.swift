import Core
import SwiftUI

@main
struct SunfoldApp: App {
    @NSApplicationDelegateAdaptor(Delegate.self) private var delegate
    @State private var model = Model()

    var body: some Scene {
        Window(AppInfo.sunfold, id: "main") { RootView(model: model).background(WindowButtonInset()).onAppear { delegate.model = model } }
            .windowStyle(.hiddenTitleBar)
            .defaultSize(width: 1240, height: 790)
            .commands {
                CommandGroup(replacing: .newItem) {}
                CommandMenu("Go") {
                    ForEach(Array(Model.Tab.allCases.enumerated()), id: \.element) { i, tab in
                        Button(tab.rawValue) { model.tab = tab }.keyboardShortcut(KeyEquivalent(Character("\(i + 1)"))).disabled(model.practising || model.profile == nil)
                    }
                }
            }
    }
}

@MainActor
final class Delegate: NSObject, NSApplicationDelegate {
    var model: Model?
    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }
    func applicationWillTerminate(_ notification: Notification) { model?.quit() }
}

/// An empty unified toolbar makes macOS place the window buttons lower and further in, so they sit inside the sidebar panel.
/// It is taken away in full screen, where it would show as a blank band.
private struct WindowButtonInset: NSViewRepresentable {
    final class Probe: NSView {
        override func viewDidMoveToWindow() {
            super.viewDidMoveToWindow()
            guard let window else { return }
            apply(to: window)
            let center = NotificationCenter.default
            center.addObserver(self, selector: #selector(entering), name: NSWindow.willEnterFullScreenNotification, object: window)
            center.addObserver(self, selector: #selector(left), name: NSWindow.didExitFullScreenNotification, object: window)
        }
        private func apply(to window: NSWindow) {
            window.toolbar = NSToolbar()
            window.toolbarStyle = .unified
            window.titlebarSeparatorStyle = .none
        }
        @objc private func entering() { window?.toolbar = nil }
        @objc private func left() { if let window { apply(to: window) } }
    }
    func makeNSView(context: Context) -> Probe { Probe() }
    func updateNSView(_ view: Probe, context: Context) {}
}
