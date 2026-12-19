// For each sound, finds the lowest confidence where alerts on the held-out
// clips are right at least 90% of the time (or the target given as an argument). Writes Training/thresholds.json.
// Run after train.swift: swift Training/tune_thresholds.swift
import CoreML
import Foundation
import SoundAnalysis

let target = Double(CommandLine.arguments.dropFirst().first ?? "0.90") ?? 0.90
let minFirings = 8

let compiled = try MLModel.compileModel(at: URL(fileURLWithPath: "Training/HarkSounds.mlmodel"))
let model = try MLModel(contentsOf: compiled)

final class Collector: NSObject, SNResultsObserving {
    var windows: [[String: Double]] = []
    func request(_ request: SNRequest, didProduce result: SNResult) {
        guard let r = result as? SNClassificationResult else { return }
        windows.append(Dictionary(uniqueKeysWithValues: r.classifications.map { ($0.identifier, $0.confidence) }))
    }
}

// (true class, window confidences)
var all: [(String, [String: Double])] = []
let root = URL(fileURLWithPath: "Training/Split/test")
for dir in try FileManager.default.contentsOfDirectory(at: root, includingPropertiesForKeys: nil)
where dir.hasDirectoryPath {
    let cls = dir.lastPathComponent
    for file in try FileManager.default.contentsOfDirectory(at: dir, includingPropertiesForKeys: nil) {
        guard let analyzer = try? SNAudioFileAnalyzer(url: file),
              let request = try? SNClassifySoundRequest(mlModel: model) else { continue }
        let collector = Collector()
        try? analyzer.add(request, withObserver: collector)
        analyzer.analyze()
        for w in collector.windows { all.append((cls, w)) }
    }
}
print("windows analysed:", all.count)

var out: [String: Double] = [:]
let classes = Set(all.map { $0.0 }).subtracting(["background"]).sorted()
for cls in classes {
    var chosen: Double?
    var line = ""
    for step in stride(from: 50, through: 99, by: 1) {
        let t = Double(step) / 100
        let fired = all.filter { ($0.1[cls] ?? 0) >= t }
        guard fired.count >= minFirings else { break }
        let right = fired.filter { $0.0 == cls }.count
        let precision = Double(right) / Double(fired.count)
        if precision >= target {
            let total = all.filter { $0.0 == cls }.count
            let recall = Double(right) / Double(max(total, 1))
            chosen = t
            line = String(format: "precision %.0f%%, recall %.0f%%, %d firings", precision * 100, recall * 100, fired.count)
            break
        }
    }
    if let chosen { out[cls] = chosen; print("\(cls): threshold \(chosen) (\(line))") }
    else { print("\(cls): no threshold reaches \(Int(target * 100))% precision") }
}
let data = try JSONSerialization.data(withJSONObject: out, options: [.prettyPrinted, .sortedKeys])
try data.write(to: URL(fileURLWithPath: "Training/thresholds.json"))
