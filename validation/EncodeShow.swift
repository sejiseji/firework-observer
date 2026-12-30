import Foundation
import AVFoundation
import CoreGraphics
import CoreVideo
import ImageIO

let fm = FileManager.default
let args = CommandLine.arguments
guard args.count == 3 else { fatalError("Usage: encode <frames-dir> <new.mp4>") }
let folder = URL(fileURLWithPath: args[1])
let out = URL(fileURLWithPath: args[2])
let paths = try fm.contentsOfDirectory(at: folder, includingPropertiesForKeys: nil)
    .filter { $0.pathExtension == "png" && $0.lastPathComponent.hasPrefix("frame-") }
    .sorted { $0.lastPathComponent < $1.lastPathComponent }
guard !paths.isEmpty,
      let firstSource = CGImageSourceCreateWithURL(paths[0] as CFURL, nil),
      let first = CGImageSourceCreateImageAtIndex(firstSource, 0, nil)
else { fatalError("No source frames") }
let width = first.width, height = first.height
let fps: Int32 = 30
guard !fm.fileExists(atPath: out.path) else { fatalError("Refusing to replace an existing movie") }
let validationDir = out.deletingLastPathComponent().appendingPathComponent(out.lastPathComponent + ".validation", isDirectory: true)
guard !fm.fileExists(atPath: validationDir.path) else { fatalError("Refusing to replace validation images") }
try fm.createDirectory(at: validationDir, withIntermediateDirectories: false)
let writer = try AVAssetWriter(outputURL: out, fileType: .mp4)
writer.shouldOptimizeForNetworkUse = true
let settings: [String: Any] = [
    AVVideoCodecKey: AVVideoCodecType.h264,
    AVVideoWidthKey: width,
    AVVideoHeightKey: height,
    AVVideoCompressionPropertiesKey: [
        AVVideoAverageBitRateKey: 2_400_000,
        AVVideoExpectedSourceFrameRateKey: fps,
        AVVideoMaxKeyFrameIntervalKey: Int(fps * 2),
        AVVideoProfileLevelKey: AVVideoProfileLevelH264HighAutoLevel
    ]
]
let input = AVAssetWriterInput(mediaType: .video, outputSettings: settings)
input.expectsMediaDataInRealTime = false
let adaptor = AVAssetWriterInputPixelBufferAdaptor(assetWriterInput: input, sourcePixelBufferAttributes: [
    kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA,
    kCVPixelBufferWidthKey as String: width,
    kCVPixelBufferHeightKey as String: height,
    kCVPixelBufferCGImageCompatibilityKey as String: true,
    kCVPixelBufferCGBitmapContextCompatibilityKey as String: true
])
guard writer.canAdd(input) else { fatalError("Writer refuses video track") }
writer.add(input)
guard writer.startWriting() else { fatalError(String(describing: writer.error)) }
writer.startSession(atSourceTime: .zero)
guard let pool = adaptor.pixelBufferPool else { fatalError("No pixel buffer pool") }
let space = CGColorSpace(name: CGColorSpace.sRGB)!
for (index,path) in paths.enumerated() {
    while !input.isReadyForMoreMediaData {
        if writer.status == .failed { fatalError(String(describing: writer.error)) }
        Thread.sleep(forTimeInterval: 0.003)
    }
    try autoreleasepool {
        guard let source = CGImageSourceCreateWithURL(path as CFURL, nil),
              let image = CGImageSourceCreateImageAtIndex(source, 0, nil),
              image.width == width && image.height == height
        else { fatalError("Unreadable frame \(index)") }
        var buffer: CVPixelBuffer?
        let result = CVPixelBufferPoolCreatePixelBuffer(nil,pool,&buffer)
        guard result == kCVReturnSuccess, let buffer else { fatalError("Pixel buffer allocation") }
        CVPixelBufferLockBaseAddress(buffer, [])
        guard let ctx = CGContext(data: CVPixelBufferGetBaseAddress(buffer), width: width,
                                  height: height, bitsPerComponent: 8,
                                  bytesPerRow: CVPixelBufferGetBytesPerRow(buffer), space: space,
                                  bitmapInfo: CGImageAlphaInfo.premultipliedFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue)
        else { fatalError("CGContext creation") }
        ctx.draw(image, in: CGRect(x:0,y:0,width:width,height:height))
        CVPixelBufferUnlockBaseAddress(buffer, [])
        guard adaptor.append(buffer,withPresentationTime: CMTime(value: Int64(index),timescale:fps))
        else { fatalError("Append \(index): \(String(describing: writer.error))") }
    }
    if index % 100 == 0 { print("ENCODE \(index)/\(paths.count)") }
}
input.markAsFinished()
let semaphore = DispatchSemaphore(value: 0)
writer.finishWriting { semaphore.signal() }
semaphore.wait()
guard writer.status == .completed else { fatalError(String(describing: writer.error)) }
let asset = AVURLAsset(url:out)
let v=asset.tracks(withMediaType:.video), a=asset.tracks(withMediaType:.audio)
let track=v[0]
let desc=track.formatDescriptions.first as! CMFormatDescription
let codec=CMFormatDescriptionGetMediaSubType(desc)
let code=String(bytes:[UInt8((codec>>24)&255),UInt8((codec>>16)&255),UInt8((codec>>8)&255),UInt8(codec&255)],encoding:.ascii) ?? "?"
print("VERIFY video_tracks=\(v.count) audio_tracks=\(a.count) width=\(track.naturalSize.width) height=\(track.naturalSize.height) fps=\(track.nominalFrameRate) duration=\(asset.duration.seconds) codec=\(code)")
let generator=AVAssetImageGenerator(asset:asset)
generator.appliesPreferredTrackTransform=true
generator.requestedTimeToleranceBefore = .zero
generator.requestedTimeToleranceAfter = .zero
for sample in [0.0, asset.duration.seconds * 0.25, asset.duration.seconds * 0.5, asset.duration.seconds * 0.75, max(0.0, asset.duration.seconds - 0.1)] {
    let time=CMTime(seconds:sample,preferredTimescale:fps)
    let image=try generator.copyCGImage(at:time,actualTime:nil)
    let url=validationDir.appendingPathComponent("decoded_\(Int(sample*10)).jpg")
    guard let dest=CGImageDestinationCreateWithURL(url as CFURL,"public.jpeg" as CFString,1,nil) else { fatalError("decode image destination") }
    CGImageDestinationAddImage(dest,image,[kCGImageDestinationLossyCompressionQuality:0.95] as CFDictionary)
    CGImageDestinationFinalize(dest)
}
print("VERIFIED decoded 5 actual encoded frames")
