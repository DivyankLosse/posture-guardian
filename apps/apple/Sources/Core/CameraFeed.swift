import SwiftUI
import AppKit
import AVFoundation

/// Delivers small BGRA frames. The camera runs only between start() and stop().
public final class CameraFeed: NSObject, AVCaptureVideoDataOutputSampleBufferDelegate {
    public enum Access { case allowed, undecided, denied }

    public var onFrame: ((CVPixelBuffer) -> Void)?
    public var onConnectionChange: (() -> Void)?
    public let session = AVCaptureSession()
    /// Set only for automated checks: pictures from a folder stand in for the camera.
    public let testFolder = ProcessInfo.processInfo.environment["TEST_FEED"]
    public private(set) var lastFrame = Date.distantPast

    /// Width over height of the pictures being sent.
    public private(set) var aspect = 16.0 / 9
    var onTestPicture: ((CVPixelBuffer) -> Void)?

    private let queue = DispatchQueue(label: "camera")
    private let interval: Double
    private var observers: [NSObjectProtocol] = []
    private var testTimer: DispatchSourceTimer?

    public init(framesPerSecond: Double) {
        interval = 1 / framesPerSecond
        super.init()
        for name in [AVCaptureDevice.wasConnectedNotification, AVCaptureDevice.wasDisconnectedNotification, AVCaptureSession.runtimeErrorNotification] {
            observers.append(NotificationCenter.default.addObserver(forName: name, object: nil, queue: .main) { [weak self] _ in self?.onConnectionChange?() })
        }
    }

    public var access: Access {
        if testFolder != nil { return .allowed }
        switch AVCaptureDevice.authorizationStatus(for: .video) {
        case .authorized: return .allowed
        case .notDetermined: return .undecided
        default: return .denied
        }
    }

    public func requestAccess() async -> Bool { await AVCaptureDevice.requestAccess(for: .video) }
    public var hasCamera: Bool { testFolder != nil || AVCaptureDevice.default(for: .video) != nil }

    /// Returns false when no camera can be opened.
    public func start() -> Bool {
        lastFrame = Date()
        if testFolder != nil { startTestFeed(); return true }
        guard let device = AVCaptureDevice.default(for: .video), let input = try? AVCaptureDeviceInput(device: device) else { return false }
        session.beginConfiguration()
        session.inputs.forEach(session.removeInput)
        session.outputs.forEach(session.removeOutput)
        guard session.canAddInput(input) else { session.commitConfiguration(); return false }
        session.addInput(input)
        let shape = CMVideoFormatDescriptionGetDimensions(device.activeFormat.formatDescription)
        let height = Int(640 * Double(shape.height) / Double(max(shape.width, 1)) / 2) * 2
        aspect = 640 / Double(height)
        let output = AVCaptureVideoDataOutput()
        output.videoSettings = [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA,
                                kCVPixelBufferWidthKey as String: 640, kCVPixelBufferHeightKey as String: height]
        output.alwaysDiscardsLateVideoFrames = true
        output.setSampleBufferDelegate(self, queue: queue)
        guard session.canAddOutput(output) else { session.commitConfiguration(); return false }
        session.addOutput(output)
        session.commitConfiguration()
        queue.async { [session] in session.startRunning() }
        return true
    }

    public func stop() {
        testTimer?.cancel()
        testTimer = nil
        queue.async { [session] in if session.isRunning { session.stopRunning() } }
    }

    public func captureOutput(_ output: AVCaptureOutput, didOutput sample: CMSampleBuffer, from connection: AVCaptureConnection) {
        guard let buffer = CMSampleBufferGetImageBuffer(sample) else { return }
        deliver(buffer)
    }

    private var lastDelivered = 0.0
    private func deliver(_ buffer: CVPixelBuffer) {
        let now = ProcessInfo.processInfo.systemUptime
        DispatchQueue.main.async { self.lastFrame = Date() }
        guard now - lastDelivered >= interval * 0.9 else { return }
        lastDelivered = now
        onFrame?(buffer)
    }

    // Shows TEST_FEED/current.png, so a check can swap the picture while the app runs. No file means no camera signal.
    private func startTestFeed() {
        let timer = DispatchSource.makeTimerSource(queue: queue)
        timer.schedule(deadline: .now(), repeating: interval)
        timer.setEventHandler { [weak self] in
            guard let self, let folder = testFolder, let buffer = Self.picture(folder + "/current.png") else { return }
            deliver(buffer)
            DispatchQueue.main.async { self.onTestPicture?(buffer) }
        }
        timer.resume()
        testTimer = timer
    }

    private static func picture(_ path: String) -> CVPixelBuffer? {
        guard let source = CGImageSourceCreateWithURL(URL(fileURLWithPath: path) as CFURL, nil), let image = CGImageSourceCreateImageAtIndex(source, 0, nil) else { return nil }
        var buffer: CVPixelBuffer?
        CVPixelBufferCreate(nil, 640, 360, kCVPixelFormatType_32BGRA, [kCVPixelBufferIOSurfacePropertiesKey: [:]] as CFDictionary, &buffer)
        guard let buffer else { return nil }
        CVPixelBufferLockBaseAddress(buffer, [])
        defer { CVPixelBufferUnlockBaseAddress(buffer, []) }
        CGContext(data: CVPixelBufferGetBaseAddress(buffer), width: 640, height: 360, bitsPerComponent: 8, bytesPerRow: CVPixelBufferGetBytesPerRow(buffer),
                  space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue)?
            .draw(image, in: CGRect(x: 0, y: 0, width: 640, height: 360))
        return buffer
    }

    public static func openSystemSettings() {
        NSWorkspace.shared.open(URL(string: "x-apple.systempreferences:com.apple.preference.security?Privacy_Camera")!)
    }
}

/// Live camera picture, mirrored like a mirror.
public struct CameraPreview: NSViewRepresentable {
    let feed: CameraFeed
    public init(feed: CameraFeed) { self.feed = feed }
    public func makeNSView(context: Context) -> NSView { PreviewView(feed) }
    public func updateNSView(_ view: NSView, context: Context) {}
}

private final class PreviewView: NSView {
    private let picture: CALayer
    init(_ feed: CameraFeed) {
        if feed.testFolder == nil {
            let layer = AVCaptureVideoPreviewLayer(session: feed.session)
            layer.videoGravity = .resizeAspectFill
            picture = layer
        } else {
            picture = CALayer()
            picture.contentsGravity = .resizeAspectFill
        }
        super.init(frame: .zero)
        wantsLayer = true
        layer?.masksToBounds = true
        layer?.addSublayer(picture)
        if feed.testFolder != nil { feed.onTestPicture = { [weak picture] in picture?.contents = CVPixelBufferGetIOSurface($0)?.takeUnretainedValue() } }
    }
    required init?(coder: NSCoder) { nil }
    override func layout() {
        super.layout()
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        picture.setAffineTransform(.identity)
        picture.frame = bounds
        picture.setAffineTransform(CGAffineTransform(scaleX: -1, y: 1))
        if let connection = (picture as? AVCaptureVideoPreviewLayer)?.connection, connection.isVideoMirroringSupported {
            connection.automaticallyAdjustsVideoMirroring = false
            connection.isVideoMirrored = false
        }
        CATransaction.commit()
    }
}
