import Core
import SwiftUI

struct PracticeScreen: View {
    @Bindable var model: Model
    var size: CGSize
    @Environment(\.accessibilityReduceMotion) private var still
    @AppStorage("previewCorner") private var corner = 1
    @AppStorage("previewSize") private var previewSize = 1
    @State private var drag = CGSize.zero

    private var id: String? { model.poseID }
    /// With no drawing to follow, the camera picture takes the large place.
    private var cameraLarge: Bool { model.withCamera && (model.swapped || drawing(id) == nil) }

    var body: some View {
        ZStack(alignment: .topLeading) {
            if model.stage == .setup { setup } else { practice }
        }
        .frame(width: size.width, height: size.height, alignment: .topLeading)
    }

    // MARK: Before starting

    private var setup: some View {
        ZStack(alignment: .topLeading) {
            PoseOnFloor(id: id, centre: size.width * 0.69, floor: size.height * 0.755, width: size.width * 0.43, height: size.height * 0.62)
            VStack(alignment: .leading, spacing: 0) {
                Button { model.stop() } label: { Label("Back", systemImage: "chevron.left").frame(height: 36).contentShape(.rect) }.buttonStyle(.plain).keyboardShortcut(.cancelAction).padding(.bottom, 18)
                Text("Make some room").font(.title(62)).fixedSize().accessibilityAddTraits(.isHeader)
                Text("\(model.index == 0 ? "First" : "Next") is \(model.pose?.title ?? ""). \(model.withCamera ? model.pose?.hint ?? "Step back until your whole body is in view." : "\(AppInfo.sunfold) keeps time. It will not check your pose.")")
                    .font(.title(22)).lineSpacing(4).frame(width: 400, alignment: .leading).fixedSize(horizontal: false, vertical: true).padding(.top, 10).padding(.bottom, 26)
                row("Check my pose with the camera", "Pictures stay on this Mac and are never saved.", $model.withCamera)
                row("Speak to me", "Pose names, corrections and the last seconds, aloud.", $model.voice)
                if let trouble = model.trouble { problem(trouble).padding(.top, 18) }
                Button(model.withCamera ? "Turn on the camera and start" : "Start") { Task { await model.start() } }.buttonStyle(Main()).keyboardShortcut(.defaultAction).padding(.top, 28)
                    .disabled(model.trouble == .engine)
            }
            .padding(.leading, 64).padding(.top, 60)
            tag
        }
    }

    private func row(_ title: String, _ text: String, _ value: Binding<Bool>) -> some View {
        Toggle(isOn: value) {
            VStack(alignment: .leading, spacing: 3) { Text(title).font(.system(size: 16, weight: .medium)); Text(text).font(.system(size: 13)).foregroundStyle(SunfoldColor.ink2) }.frame(maxWidth: .infinity, alignment: .leading)
        }
        .toggleStyle(.switch).accessibilityLabel(title).tint(SunfoldColor.ember).frame(width: 420, height: 64).overlay(alignment: .top) { Rectangle().fill(SunfoldColor.line).frame(height: 1) }
    }

    @ViewBuilder private func problem(_ trouble: Model.Trouble) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            switch trouble {
            case .denied:
                Text("\(AppInfo.sunfold) is not allowed to use the camera. Allow it in System Settings, or turn the camera off above and follow the timer.")
                Button("Open System Settings") { CameraFeed.openSystemSettings() }
            case .noCamera: Text("No camera was found. Connect one, or turn the camera off above and follow the timer.")
            case .engine:
                Text("The part of \(AppInfo.sunfold) that checks poses closed unexpectedly. Poses you finished are saved.")
                Button("Restart it") { model.reopenEngine() }
            }
        }
        .font(.system(size: 14)).padding(14).frame(width: 420, alignment: .leading).background(SunfoldColor.card, in: .rect(cornerRadius: 14))
    }

    // MARK: Practice

    private var practice: some View {
        let d = min(size.height * 0.7, size.width * 0.46), x = size.width * 0.56
        return ZStack(alignment: .topLeading) {
            if cameraLarge {
                CameraPicture(model: model).frame(width: d * 1.12, height: d * 1.12 / model.camera.aspect).clipShape(.rect(cornerRadius: 26)).position(x: x, y: size.height * 0.43).transition(.opacity)
            } else {
                PoseOnFloor(id: id, centre: x, floor: size.height * 0.775, width: d * 1.2, height: d * 0.98)
            }
            words.frame(width: max(size.width * 0.56 - d / 2 - (cameraLarge ? 140 : 100), 260), alignment: .leading).padding(.leading, 56).frame(maxHeight: .infinity, alignment: .center).offset(y: -size.height * 0.04)
            if model.withCamera, !(cameraLarge && drawing(id) == nil) { small }
            bar.frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .bottom).padding(.bottom, 26)
            tag
        }
    }

    private var words: some View {
        VStack(alignment: .leading, spacing: 6) {
            Text(model.plan.count > 1 ? "\(model.pose?.title ?? ""), \(model.index + 1) of \(model.plan.count)" : model.pose?.title ?? "").font(.title(24))
            if let number = model.number { Text(number).font(.title(min(size.height * 0.26, 210))).lineLimit(1).fixedSize().contentTransition(.identity).padding(.vertical, -16)
                .accessibilityLabel(model.stage == .countdown ? "Starting in \(number)" : "\(number) seconds left") }
            Text(model.cue).font(.title(size.height > 900 ? 54 : 44)).lineSpacing(-2).fixedSize(horizontal: false, vertical: true)
                .foregroundStyle(correcting ? SunfoldColor.ember : SunfoldColor.ink)
                .accessibilityAddTraits(.updatesFrequently)
            if model.stage == .ready {
                Text(model.withCamera ? "Counting starts by itself once your whole body is in view." : "Take your time.").font(.system(size: 17)).padding(.top, 8)
                Button(model.withCamera ? "Start in 10 seconds" : "Start") { model.startCount(model.withCamera ? 10 : 5, manual: true) }.buttonStyle(Main()).keyboardShortcut(.defaultAction).padding(.top, 12)
            }
        }
    }
    private var correcting: Bool { model.stage == .hold && model.withCamera && model.live?.good != true }

    /// The smaller of the two pictures. Drag it to any corner; click it to exchange the pictures.
    private var small: some View {
        let w = [200.0, 270, 360][previewSize], h = w / model.camera.aspect, m = 24.0
        let left = corner % 2 == 0, top = corner < 2
        let home = CGPoint(x: left ? m + w / 2 : size.width - m - w / 2, y: top ? 52 + h / 2 : size.height - m - h / 2)
        return Group {
            if cameraLarge, let picture = drawing(id) { Image(picture: picture).resizable().scaledToFit().padding(12).frame(width: w, height: h).background(SunfoldColor.sunB) } else { CameraPicture(model: model) }
        }
        .frame(width: w, height: h).clipShape(.rect(cornerRadius: 18))
        .overlay { RoundedRectangle(cornerRadius: 18).strokeBorder(SunfoldColor.card.opacity(0.9), lineWidth: 2) }
        .shadow(color: .black.opacity(0.18), radius: 14, y: 6)
        .position(x: home.x + drag.width, y: home.y + drag.height)
        .gesture(DragGesture().onChanged { drag = $0.translation }.onEnded { value in
            let x = home.x + value.predictedEndTranslation.width, y = home.y + value.predictedEndTranslation.height
            withAnimation(still ? nil : .spring(duration: 0.45, bounce: 0.15)) { corner = (x < size.width / 2 ? 0 : 1) + (y < size.height / 2 ? 0 : 2); drag = .zero }
        })
        .onTapGesture { withAnimation(still ? nil : .easeInOut(duration: 0.3)) { model.swapped.toggle() } }
        .accessibilityElement().accessibilityLabel(cameraLarge ? "Instructor, small" : "Your camera, small").accessibilityAddTraits(.isButton)
        .accessibilityAction { model.swapped.toggle() }
    }

    private var bar: some View {
        HStack(spacing: 6) {
            Control(model.stage == .paused ? "Resume" : "Pause", model.stage == .paused ? "play.fill" : "pause.fill") { model.togglePause() }.keyboardShortcut(.space, modifiers: [])
            Control(model.index + 1 < model.plan.count ? "Next pose" : "Finish", "forward.end.fill") { model.advance() }.keyboardShortcut(.rightArrow, modifiers: [])
            if model.withCamera {
                if drawing(id) != nil { Control("Swap pictures", "rectangle.2.swap") { model.swapped.toggle() }.keyboardShortcut("s", modifiers: []) }
                Control("Preview size", "arrow.up.left.and.arrow.down.right") { withAnimation(still ? nil : .spring(duration: 0.35)) { previewSize = (previewSize + 1) % 3 } }
            }
            Control(model.voice ? "Voice on" : "Voice off", model.voice ? "speaker.wave.2.fill" : "speaker.slash.fill") { model.voice.toggle() }.keyboardShortcut("v", modifiers: [])
            Control("End", "xmark") { model.stop() }.keyboardShortcut(.cancelAction)
        }
        .padding(6).floatingGlass(in: .capsule)
    }

    private var tag: some View {
        MissingDrawing(pose: id)
            .padding(.leading, 92).padding(.top, 14)
    }
}

private struct Control: View {
    var title: String, icon: String, action: () -> Void
    init(_ title: String, _ icon: String, action: @escaping () -> Void) { self.title = title; self.icon = icon; self.action = action }
    var body: some View {
        Button(action: action) {
            HStack(spacing: 8) { Image(systemName: icon).frame(width: 18); Text(title) }.font(.system(size: 14, weight: .medium)).padding(.horizontal, 14).frame(height: 44).contentShape(.capsule)
        }
        .buttonStyle(.plain)
    }
}

/// The person's own picture with the joints the checks read.
private struct CameraPicture: View {
    var model: Model
    var body: some View {
        ZStack {
            Color.black
            if model.cameraOn {
                CameraPreview(feed: model.camera)
                Canvas { context, size in
                    guard let points = model.live?.points, model.tracking else { return }
                    let at = { (name: String) -> CGPoint? in points[name].map { CGPoint(x: (1 - $0[0]) * size.width, y: $0[1] * size.height) } }
                    let tint = model.live?.good == true ? Color.white : SunfoldColor.jointOff
                    for side in ["left", "right"] {
                        let chain = ["wrist", "elbow", "shoulder", "hip", "knee", "ankle"].map { at("\(side)_\($0)") }
                        for (a, b) in zip(chain, chain.dropFirst()) { if let a, let b { context.stroke(Path { $0.move(to: a); $0.addLine(to: b) }, with: .color(tint), style: StrokeStyle(lineWidth: max(2, size.width / 130), lineCap: .round)) } }
                    }
                    for joint in ["shoulder", "hip"] { if let a = at("left_\(joint)"), let b = at("right_\(joint)") { context.stroke(Path { $0.move(to: a); $0.addLine(to: b) }, with: .color(tint), lineWidth: max(2, size.width / 130)) } }
                }
            } else { Text("Camera off").font(.system(size: 14)).foregroundStyle(.white) }
        }
    }
}
