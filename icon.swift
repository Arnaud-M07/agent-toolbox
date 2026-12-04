// Draws AppIcon.icns. To regenerate it: swiftc icon.swift -o /tmp/mkicon && /tmp/mkicon
import Cocoa

func rgb(_ hex: Int) -> NSColor {
    NSColor(srgbRed: CGFloat(hex >> 16 & 255) / 255, green: CGFloat(hex >> 8 & 255) / 255, blue: CGFloat(hex & 255) / 255, alpha: 1)
}
func box(_ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ r: CGFloat) -> NSBezierPath {
    NSBezierPath(roundedRect: NSRect(x: x, y: y, width: w, height: w), xRadius: r, yRadius: r)
}

let dir = FileManager.default.temporaryDirectory.appendingPathComponent("AppIcon.iconset")
try! FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
for size in [16, 32, 128, 256, 512] {
    for scale in [1, 2] {
        let px = size * scale
        let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: px, pixelsHigh: px, bitsPerSample: 8, samplesPerPixel: 4,
                                   hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
        NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
        let t = NSAffineTransform()
        t.scale(by: CGFloat(px) / 1024)
        t.concat()
        // macOS grid: 824 background centered in 1024
        NSGradient(starting: rgb(0x16161c), ending: rgb(0x36364a))!.draw(in: box(100, 100, 824, 185), angle: 90)
        // four tiles in the app's type colors; the last one, rotated, suggests a module being added
        for (color, x, y) in [(0x9a5bd9, 232, 532), (0x3b7ddd, 532, 532), (0x2f9e6e, 232, 232)] {
            rgb(color).setFill()
            box(CGFloat(x), CGFloat(y), 260, 62).fill()
        }
        let tilt = NSAffineTransform()
        tilt.translateX(by: 674, yBy: 350)
        tilt.rotate(byDegrees: -14)
        tilt.concat()
        rgb(0xf0953a).setFill()
        box(-130, -130, 260, 62).fill()
        NSGraphicsContext.current!.flushGraphics()
        let name = "icon_\(size)x\(size)\(scale == 2 ? "@2x" : "").png"
        try! rep.representation(using: .png, properties: [:])!.write(to: dir.appendingPathComponent(name))
    }
}
let p = Process()
p.executableURL = URL(fileURLWithPath: "/usr/bin/iconutil")
p.arguments = ["-c", "icns", dir.path, "-o", "AppIcon.icns"]
try! p.run()
p.waitUntilExit()
precondition(p.terminationStatus == 0, "iconutil failed")
