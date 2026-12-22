#!/bin/bash
# usage: build.sh <name>.svg <out.icns>
set -e
w=$(mktemp -d)/i.iconset; mkdir "$w"
cat > "$w/../r.swift" <<'S'
import AppKit
let image = NSImage(contentsOfFile: CommandLine.arguments[1])!
for size in [16, 32, 128, 256, 512] { for scale in [1, 2] {
    let n = size * scale
    let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: n, pixelsHigh: n, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
    image.draw(in: NSRect(x: 0, y: 0, width: n, height: n))
    let name = "icon_\(size)x\(size)\(scale == 2 ? "@2x" : "").png"
    try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: CommandLine.arguments[2] + "/" + name))
} }
S
swift "$w/../r.swift" "$1" "$w"
iconutil -c icns "$w" -o "$2"
