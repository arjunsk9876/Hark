// For each sound, finds the lowest confidence where alerts on the held-out
// clips are right at least 90% of the time (or the target given as an argument). Writes Training/thresholds.json.
// Run after train.swift: swift Training/tune_thresholds.swift [precision] [repeats] [model path]
import CoreML
import Foundation
import SoundAnalysis

let target = Double(CommandLine.arguments.dropFirst().first ?? "0.90") ?? 0.90
let minFirings = 8
// Number of windows in a row that must pass before an alert (2nd argument).
let repeats = max(1, Int(CommandLine.arguments.dropFirst(2).first ?? "1") ?? 1)

let modelPath = CommandLine.arguments.dropFirst(3).first ?? "Training/HarkSounds.mlmodel"
let compiled = try MLModel.compileModel(at: URL(fileURLWithPath: modelPath))
let model = try MLModel(contentsOf: compiled)

final class Collector: NSObject, SNResultsObserving {
    var windows: [[String: Double]] = []
    func request(_ request: SNRequest, didProduce result: SNResult) {
        guard let r = result as? SNClassificationResult else { return }
        windows.append(Dictionary(uniqueKeysWithValues: r.classifications.map { ($0.identifier, $0.confidence) }))
    }
}

// (true class, window confidences, number of earlier windows in a row for this clip)
var all: [(String, [String: Double])] = []
var clipOf: [Int] = []
var clipCount = 0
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
        for w in collector.windows { all.append((cls, w)); clipOf.append(clipCount) }
        clipCount += 1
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
        // A window fires only if it and the previous `repeats - 1` windows of the
        // same clip all pass the threshold.
        var fired: [(String, [String: Double])] = []
        for i in all.indices {
            let ok = (0..<repeats).allSatisfy { k in
                i - k >= 0 && clipOf[i - k] == clipOf[i] && (all[i - k].1[cls] ?? 0) >= t
            }
            if ok { fired.append(all[i]) }
        }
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
try data.write(to: URL(fileURLWithPath: repeats == 1 ? "Training/thresholds.json" : "Training/thresholds_repeat\(repeats).json"))
