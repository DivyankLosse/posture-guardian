// swift-tools-version: 6.2
import PackageDescription

let settings: [SwiftSetting] = [.swiftLanguageMode(.v5)]
let package = Package(
    name: "KeelAndSunfold",
    platforms: [.macOS(.v15)],
    targets: [
        .target(name: "Core", swiftSettings: settings),
        .executableTarget(name: "Keel", dependencies: ["Core"], swiftSettings: settings),
        .executableTarget(name: "Sunfold", dependencies: ["Core"], swiftSettings: settings),
        .testTarget(name: "CoreTests", dependencies: ["Core"], path: "Tests/CoreTests", swiftSettings: settings),
    ]
)
