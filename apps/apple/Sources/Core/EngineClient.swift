import CoreVideo
import Foundation

/// Runs the engine helper and talks to it over its standard input and output.
/// Frames are sent one at a time: the next goes only after the helper has answered the last.
public final class EngineClient {
    public var onMessage: ((String, Data) -> Void)?
    public var onExit: (() -> Void)?

    private let app: String
    private let process = Process()
    private let input = Pipe(), output = Pipe()
    private let writer = DispatchQueue(label: "engine.writer")
    private var buffer = Data()
    private let lock = NSLock()
    private var waiting = false
    private var closing = false

    public init(app: String) { self.app = app }

    /// Seconds since 1970 that never jump when the clock is corrected.
    public static func now() -> Double {
        let (wall, ticks) = origin
        return wall + Double(clock_gettime_nsec_np(CLOCK_MONOTONIC_RAW) - ticks) / 1e9
    }
    private static let origin = (Date().timeIntervalSince1970, clock_gettime_nsec_np(CLOCK_MONOTONIC_RAW))

    public func start() throws {
        signal(SIGPIPE, SIG_IGN)
        let environment = ProcessInfo.processInfo.environment
        if let script = environment["ENGINE_SCRIPT"], let python = environment["ENGINE_PYTHON"] {
            process.executableURL = URL(fileURLWithPath: python)
            process.arguments = [script, app]
        } else {
            process.executableURL = Bundle.main.resourceURL!.appendingPathComponent("engine/engine-host")
            process.arguments = [app]
        }
        let support = try FileManager.default.url(for: .applicationSupportDirectory, in: .userDomainMask, appropriateFor: nil, create: true)
        process.environment = environment.merging(["LOCALAPPDATA": environment["DATA_FOLDER"] ?? support.path]) { $1 }
        process.standardInput = input
        process.standardOutput = output
        process.standardError = FileHandle.nullDevice
        process.terminationHandler = { [weak self] _ in
            DispatchQueue.main.async {
                guard let self, !self.closing else { return }
                self.onExit?()
            }
        }
        output.fileHandleForReading.readabilityHandler = { [weak self] in self?.receive($0.availableData) }
        try process.run()
    }

    public func send(_ command: String, _ fields: [String: Any] = [:]) {
        var message = fields
        message["cmd"] = command
        message["t"] = fields["t"] ?? Self.now()
        guard let line = try? JSONSerialization.data(withJSONObject: message) else { return }
        writer.async { [input] in try? input.fileHandleForWriting.write(contentsOf: line + Data([10])) }
    }

    /// False when the helper is still busy with the previous frame, which is then dropped.
    @discardableResult
    public func send(frame: CVPixelBuffer) -> Bool {
        guard claim() else { return false }
        CVPixelBufferLockBaseAddress(frame, .readOnly)
        defer { CVPixelBufferUnlockBaseAddress(frame, .readOnly) }
        let width = CVPixelBufferGetWidth(frame), height = CVPixelBufferGetHeight(frame)
        let stride = CVPixelBufferGetBytesPerRow(frame)
        guard let base = CVPixelBufferGetBaseAddress(frame) else { release(); return false }
        var packet = Data("{\"cmd\":\"frame\",\"w\":\(width),\"h\":\(height),\"t\":\(Self.now())}\n".utf8)
        packet.reserveCapacity(packet.count + width * height * 4)
        for row in 0..<height { packet.append(Data(bytes: base + row * stride, count: width * 4)) }
        writer.async { [input] in try? input.fileHandleForWriting.write(contentsOf: packet) }
        return true
    }

    public func reportLostCamera() {
        guard claim() else { return }
        send("lost")
    }

    /// Ends the helper. It saves the session itself before leaving.
    public func close() {
        closing = true
        writer.async { [input, process] in
            try? input.fileHandleForWriting.close()
            DispatchQueue.global().asyncAfter(deadline: .now() + 4) { if process.isRunning { process.terminate() } }
        }
    }

    public func closeAndWait() {
        close()
        writer.sync {}
        let limit = Date().addingTimeInterval(3)
        while process.isRunning && Date() < limit { usleep(20_000) }
    }

    private func claim() -> Bool { lock.withLock { if waiting { return false }; waiting = true; return true } }
    private func release() { lock.withLock { waiting = false } }

    private struct Envelope: Decodable { let type: String; let cmd: String? }

    private func receive(_ data: Data) {
        if data.isEmpty { output.fileHandleForReading.readabilityHandler = nil; return }
        buffer.append(data)
        while let end = buffer.firstIndex(of: 10) {
            let line = Data(buffer[buffer.startIndex..<end])
            buffer.removeSubrange(buffer.startIndex...end)
            guard let envelope = try? JSONDecoder().decode(Envelope.self, from: line) else { continue }
            let framed = envelope.cmd == "frame" || envelope.cmd == "lost"
            if envelope.type == "state" || envelope.type == "practice" || (envelope.type == "error" && framed) { release() }
            DispatchQueue.main.async { if !self.closing { self.onMessage?(envelope.type, line) } }    // a late answer must not reach the next session
        }
    }
}
