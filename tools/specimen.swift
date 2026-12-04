// Draw docs/specimen.png from the variable families in dist/. macOS only.
//   swift tools/specimen.swift dist docs/specimen.png
import AppKit

let dist = URL(fileURLWithPath: CommandLine.arguments[1])
let target = URL(fileURLWithPath: CommandLine.arguments[2])
for file in try FileManager.default.contentsOfDirectory(at: dist, includingPropertiesForKeys: nil)
where file.pathExtension == "ttf" {
  CTFontManagerRegisterFontsForURL(file as CFURL, .process, nil)
}

let width = 1200, height = 610
let rep = NSBitmapImageRep(
  bitmapDataPlanes: nil, pixelsWide: width * 2, pixelsHigh: height * 2, bitsPerSample: 8,
  samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB,
  bytesPerRow: 0, bitsPerPixel: 0)!
rep.size = NSSize(width: width, height: height)
NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
NSColor(srgbRed: 0.07, green: 0.08, blue: 0.10, alpha: 1).setFill()
NSRect(x: 0, y: 0, width: width, height: height).fill()

func rgb(_ hex: Int) -> NSColor {
  NSColor(srgbRed: CGFloat(hex >> 16 & 255) / 255, green: CGFloat(hex >> 8 & 255) / 255,
          blue: CGFloat(hex & 255) / 255, alpha: 1)
}
func face(_ postScriptName: String, _ size: CGFloat) -> NSFont {
  guard let font = NSFont(name: postScriptName, size: size) else { fatalError("font not found: \(postScriptName)") }
  return font
}
func line(_ parts: [(String, NSFont, NSColor)], top: CGFloat) {
  let text = NSMutableAttributedString()
  for (string, font, color) in parts {
    text.append(NSAttributedString(string: string, attributes: [.font: font, .foregroundColor: color]))
  }
  text.draw(at: NSPoint(x: 48, y: CGFloat(height) - top - text.size().height))
}

let grey = rgb(0x7d8590), light = rgb(0xe6edf3), green = rgb(0x8ddb8c), purple = rgb(0xd2a8ff), orange = rgb(0xffa657)
var top: CGFloat = 36
for (code, upright) in [("Ne", "Neon"), ("Ar", "Argon"), ("Xe", "Xenon"), ("Kr", "Krypton")] {
  let ps = "Monasplice\(code)RnVar"
  let regular = face("\(ps)-Regular", 26), italic = face("\(ps)-Italic", 26)
  let bold = face("\(ps)-Bold", 26), boldItalic = face("\(ps)-BoldItalic", 26)
  line([("Monasplice \(code)Rn Var", face("\(ps)-Medium", 13), light),
        ("   \(upright) upright, Radon italic", face("\(ps)-Regular", 13), grey)], top: top)
  line([("// Italic text comes from a different font.", italic, green)], top: top + 30)
  line([("const ", bold, purple), ("family = splice(upright, ", regular, light), ("italic", italic, orange),
        (", ", regular, light), ("boldItalic", boldItalic, orange), (");", regular, light)], top: top + 68)
  top += 138
}
try rep.representation(using: .png, properties: [:])!.write(to: target)
