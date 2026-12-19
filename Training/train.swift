// Trains a sound classifier with Create ML from Training/Split/{train,test}.
// Run Training/split_data.py first.
// Usage: swift Training/train.swift [iterations] [overlap] [output]
import CreateML
import Foundation

let args = Array(CommandLine.arguments.dropFirst())
let iterations = Int(args.count > 0 ? args[0] : "25") ?? 25
let overlap = Double(args.count > 1 ? args[1] : "0.5") ?? 0.5
let output = args.count > 2 ? args[2] : "Training/HarkSounds.mlmodel"

let train = MLSoundClassifier.DataSource.labeledDirectories(
    at: URL(fileURLWithPath: "Training/Split/train"))
let test = MLSoundClassifier.DataSource.labeledDirectories(
    at: URL(fileURLWithPath: "Training/Split/test"))

let parameters = MLSoundClassifier.ModelParameters(
    validation: .split(strategy: .automatic),
    maxIterations: iterations,
    overlapFactor: overlap)

let classifier = try MLSoundClassifier(trainingData: train, parameters: parameters)
let metrics = classifier.evaluation(on: test)

print("settings: iterations \(iterations), overlap \(overlap)")
print("Train accuracy:", 1 - classifier.trainingMetrics.classificationError)
print("Validation accuracy:", 1 - classifier.validationMetrics.classificationError)
print("Held-out test accuracy (unseen uploaders):", 1 - metrics.classificationError)
print(metrics)

try FileManager.default.createDirectory(
    at: URL(fileURLWithPath: output).deletingLastPathComponent(), withIntermediateDirectories: true)
try classifier.write(to: URL(fileURLWithPath: output),
                     metadata: MLModelMetadata(author: "Hark",
                                               shortDescription: "Extra outdoor sounds",
                                               version: "1"))
