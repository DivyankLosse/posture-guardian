import AppKit
import SwiftUI
import XCTest
@testable import Core

/// Real keys come from the environment (KEY_KEEL, KEY_SUNFOLD) and are kept in memory only.
/// Failure messages never print them. Everything written to disk uses a made-up key.
@MainActor final class LicenseTests: XCTestCase {
    private let t = 1_000_000.0, day = 86400.0
    private let madeUp = "00000-11111-22222-33333-44444"
    private var fakes: Set<String> { [License.fingerprint(License.clean(madeUp), app: "keel")] }

    private func state(_ now: Double, _ last: Double, _ key: String? = nil, app: String = "keel") -> License.State {
        License.state(now: now, first: t, last: last, key: key, app: app)
    }

    func testTrialCases() {
        XCTAssertEqual(state(t, t), .trial(days: 7))
        XCTAssertEqual(state(t + 1, t), .trial(days: 7))
        XCTAssertEqual(state(t + day, t), .trial(days: 6))
        XCTAssertEqual(state(t + 7 * day - 1, t), .trial(days: 1))
        XCTAssertEqual(state(t + 7 * day, t), .ended)
        XCTAssertEqual(state(t - 5 * day, t + 8 * day), .ended)
        XCTAssertEqual(state(t - 5 * day, t), .trial(days: 7))
    }

    func testRealKeys() throws {
        let environment = ProcessInfo.processInfo.environment
        for (app, other, name) in [("keel", "sunfold", "KEY_KEEL"), ("sunfold", "keel", "KEY_SUNFOLD")] {
            guard let key = environment[name], !key.isEmpty else { throw XCTSkip("set \(name) to run the real key cases") }
            XCTAssertTrue(state(t + 90 * day, t, key, app: app) == .active, "\(app): own key")
            XCTAssertTrue(state(t + 90 * day, t, key, app: other) == .ended, "\(app): key for the other app")
            XCTAssertTrue(state(t + 90 * day, t, key.lowercased().replacingOccurrences(of: "-", with: " "), app: app) == .active, "\(app): retyped")
            let store = LicenseStore(app: app, file: nil, defaults: nil)
            XCTAssertTrue(store.activate(key) && store.state == .active, "\(app): store")
        }
    }

    func testCleaningAndGroups() {
        XCTAssertEqual(License.clean(" oil-ab_c é9\n"), "011ABC9")
        XCTAssertEqual(License.grouped("abcdefgh"), "ABCDE-FGH")
        XCTAssertEqual(License.grouped("abcde"), "ABCDE")
        XCTAssertEqual(License.grouped(String(repeating: "7", count: 40)).count, 29)
    }

    func testRecord() throws {
        let folder = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        let file = folder.appendingPathComponent("Keel/license.json"), suite = "license-test-" + UUID().uuidString
        let defaults = UserDefaults(suiteName: suite)!
        defer { try? FileManager.default.removeItem(at: folder); defaults.removePersistentDomain(forName: suite) }
        var now = t
        func open() -> LicenseStore { LicenseStore(app: "keel", file: file, defaults: defaults, keys: fakes, clock: { now }) }
        func saved() throws -> [String: Any] { try XCTUnwrap(try JSONSerialization.jsonObject(with: Data(contentsOf: file)) as? [String: Any]) }

        let store = open()
        XCTAssertEqual(store.state, .trial(days: 7))
        XCTAssertTrue(try saved()["key"] is NSNull)
        now = t + 3599; store.refresh()
        XCTAssertEqual(try saved()["last"] as? Double, t)
        now = t + 3600; store.refresh()
        XCTAssertEqual(try saved()["last"] as? Double, t + 3600)

        // The earliest first and the latest last of the two copies win; an unreadable copy is ignored.
        try Data("not json".utf8).write(to: file)
        now = t + 6 * day
        XCTAssertEqual(open().state, .trial(days: 1))
        try Data(#"{"first":\#(t - 2 * day),"last":\#(t),"key":null}"#.utf8).write(to: file)
        XCTAssertEqual(open().state, .ended)
        XCTAssertEqual(try saved()["first"] as? Double, t - 2 * day)

        // Setting the clock back gains nothing, and an ended trial refuses and opens the sheet.
        now = t - 30 * day
        let ended = open()
        XCTAssertFalse(ended.allows())
        XCTAssertTrue(ended.asking)
        XCTAssertFalse(ended.activate("AAAAA-AAAAA-AAAAA-AAAAA-AAAAA"))
        XCTAssertTrue(ended.activate(madeUp))
        XCTAssertTrue(ended.allows())
        XCTAssertEqual(ended.line, "Activated, key ending 44444")
        try FileManager.default.removeItem(at: file)
        XCTAssertEqual(open().state, .active)      // the settings copy brings the key back

        // A key from a later build does not count here, but is not lost.
        now = t
        defaults.removePersistentDomain(forName: suite)
        try Data(#"{"first":\#(t),"last":\#(t),"key":"LATER"}"#.utf8).write(to: file)
        XCTAssertEqual(open().state, .trial(days: 7))
        XCTAssertEqual(try saved()["key"] as? String, "LATER")
    }

    /// Types into the real field one character at a time, so that the dashes cannot move the cursor.
    func testTypingInTheSheet() throws {
        let store = LicenseStore(app: "keel", file: nil, defaults: nil, keys: fakes)
        let sheet = ActivationSheet(store: store, title: .title, ink: .primary, back: .white, warn: .red, primary: Bare(), secondary: Bare())
        _ = NSApplication.shared
        let window = NSWindow(contentRect: NSRect(x: -3000, y: -3000, width: 440, height: 300), styleMask: [.titled], backing: .buffered, defer: false)
        window.contentView = NSHostingView(rootView: sheet)
        window.orderFrontRegardless()
        defer { window.orderOut(nil) }
        func settle() { RunLoop.main.run(until: Date().addingTimeInterval(0.05)) }
        func find(_ view: NSView) -> NSTextField? { if let field = view as? NSTextField, field.isEditable { return field }; return view.subviews.lazy.compactMap(find).first }
        settle()
        let field = try XCTUnwrap(find(window.contentView!))
        window.makeFirstResponder(field)
        let editor = try XCTUnwrap(field.currentEditor() as? NSTextView)
        for c in "oooooIIIII22222333" { editor.insertText(String(c), replacementRange: editor.selectedRange()); settle() }
        XCTAssertEqual(editor.string, "00000-11111-22222-333")
        for _ in 0..<3 { editor.deleteBackward(nil); settle() }
        XCTAssertEqual(editor.string, "00000-11111-22222")
        editor.selectAll(nil)
        editor.insertText(madeUp.replacingOccurrences(of: "-", with: ""), replacementRange: editor.selectedRange()); settle()
        XCTAssertEqual(editor.string, madeUp)

        // One Return activates, and the thank-you stays: the same press must not also reach its Done button.
        let enter = try XCTUnwrap(NSEvent.keyEvent(with: .keyDown, location: .zero, modifierFlags: [], timestamp: 0, windowNumber: window.windowNumber, context: nil, characters: "\r", charactersIgnoringModifiers: "\r", isARepeat: false, keyCode: 36))
        if !window.performKeyEquivalent(with: enter) { window.sendEvent(enter) }
        settle()
        let closed = !window.isVisible || find(window.contentView!) != nil
        XCTAssertEqual(store.state, .active)
        XCTAssertFalse(closed, "the field should have given way to the thank-you")
    }
}

private struct Bare: ButtonStyle { func makeBody(configuration: Configuration) -> some View { configuration.label } }
