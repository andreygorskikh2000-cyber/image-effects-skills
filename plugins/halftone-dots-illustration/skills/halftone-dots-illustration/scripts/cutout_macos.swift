// usage: swift cutout_macos.swift IN.png OUT.png   (macOS 14+; white = subject)
import CoreImage
import Foundation
import Vision

func fail(_ s: String) -> Never { FileHandle.standardError.write((s + "\n").data(using: .utf8)!); exit(1) }
let a = CommandLine.arguments
guard a.count == 3 else { fail("usage: IN OUT") }
guard #available(macOS 14.0, *) else { fail("needs macOS 14") }
let handler = VNImageRequestHandler(url: URL(fileURLWithPath: a[1]))
let request = VNGenerateForegroundInstanceMaskRequest()
do {
    try handler.perform([request])
    guard let r = request.results?.first else { fail("no subject found") }
    let buffer = try r.generateScaledMaskForImage(forInstances: r.allInstances, from: handler)
    try CIContext().writePNGRepresentation(of: CIImage(cvPixelBuffer: buffer), to: URL(fileURLWithPath: a[2]),
                                           format: .L8, colorSpace: CGColorSpace(name: CGColorSpace.linearGray)!)
} catch { fail("\(error)") }
