import XCTest
@testable import Core

/// With a stand-in for the helper that answers every line, and once more when it is told to close.
@MainActor final class EngineClientTests: XCTestCase {
    func testNothingArrivesAfterClosing() throws {
        let script = FileManager.default.temporaryDirectory.appendingPathComponent("\(UUID().uuidString).sh")
        try "while read -r line; do echo '{\"type\":\"summary\"}'; done; echo '{\"type\":\"summary\"}'".write(to: script, atomically: true, encoding: .utf8)
        defer { try? FileManager.default.removeItem(at: script); unsetenv("ENGINE_SCRIPT"); unsetenv("ENGINE_PYTHON") }
        setenv("ENGINE_SCRIPT", script.path, 1); setenv("ENGINE_PYTHON", "/bin/sh", 1)
        let client = EngineClient(app: "keel"), heard = expectation(description: "answer")
        var count = 0
        client.onMessage = { _, _ in count += 1; if count == 1 { heard.fulfill() } }
        try client.start()
        client.send("history")
        wait(for: [heard], timeout: 5)
        client.closeAndWait()
        RunLoop.main.run(until: Date() + 0.5)
        XCTAssertEqual(count, 1)
    }
}
