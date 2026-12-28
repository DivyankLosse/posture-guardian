import SwiftUI

/// One field for the key. Each app passes in its own type, colours and buttons.
public struct ActivationSheet<Primary: ButtonStyle, Secondary: ButtonStyle>: View {
    private let store: LicenseStore
    private let title: Font, ink: Color, back: Color, warn: Color
    private let primary: Primary, secondary: Secondary
    @State private var text = ""
    @State private var wrong = false
    @State private var thanked = false
    @FocusState private var focused: Bool
    @Environment(\.dismiss) private var dismiss

    public init(store: LicenseStore, title: Font, ink: Color, back: Color, warn: Color, primary: Primary, secondary: Secondary) {
        self.store = store; self.title = title; self.ink = ink; self.back = back; self.warn = warn; self.primary = primary; self.secondary = secondary
    }

    private var ready: Bool { License.clean(text).count == 25 }
    private let refusal = "That key was not recognised. Check it against the one you were given."

    public var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            Text(thanked ? "\(store.name) is activated. Thank you." : "Activate \(store.name)")
                .font(title).fixedSize(horizontal: false, vertical: true).accessibilityAddTraits(.isHeader)
            if thanked {
                HStack { Spacer(); Button("Done") { dismiss() }.buttonStyle(primary).keyboardShortcut(.defaultAction) }
            } else {
                Text(store.state == .ended ? store.endedText : "Type or paste the key you were given.").font(.body).fixedSize(horizontal: false, vertical: true)
                field
                if wrong { Text(refusal).font(.callout.weight(.medium)).foregroundStyle(warn).fixedSize(horizontal: false, vertical: true) }
                HStack(spacing: 10) {
                    Spacer()
                    Button("Not now") { dismiss() }.buttonStyle(secondary).keyboardShortcut(.cancelAction)
                    Button("Activate", action: activate).buttonStyle(primary).keyboardShortcut(.defaultAction).disabled(!ready).opacity(ready ? 1 : 0.4)
                }
                .padding(.top, 4)
            }
        }
        .foregroundStyle(ink)
        .padding(24)
        .frame(width: 440)
        .onExitCommand { dismiss() }
        .presentationBackground(back)
        .onAppear { focused = true }
    }

    private var field: some View {
        TextField("XXXXX-XXXXX-XXXXX-XXXXX-XXXXX", text: $text)
            .textFieldStyle(.plain)
            .autocorrectionDisabled()
            .font(.system(size: 19, weight: .medium, design: .monospaced))
            .padding(.horizontal, 12).frame(height: 50)
            .background(ink.opacity(0.08), in: .rect(cornerRadius: 10))
            .overlay { RoundedRectangle(cornerRadius: 10).strokeBorder(wrong ? warn : ink.opacity(focused ? 0.9 : 0.4), lineWidth: focused ? 2 : 1) }
            .focused($focused)
            .accessibilityLabel("Activation key")
            .onSubmit(activate)
            .onChange(of: text) {
                let formatted = License.grouped(text)
                if formatted != text { text = formatted }
                wrong = false
            }
    }

    private func activate() {
        guard ready, !thanked else { return }
        if store.activate(text) { thanked = true } else { wrong = true }
        AccessibilityNotification.Announcement(thanked ? "\(store.name) is activated. Thank you." : refusal).post()
    }
}
