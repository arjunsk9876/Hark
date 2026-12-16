// Trains HarkSounds.mlmodel with Create ML from Training/Split/{train,test}.
// Run Training/split_data.py first. Usage: swift Training/train.swift
import CreateML
import Foundation

let train = MLSoundClassifier.DataSource.labeledDirectories(
    at: URL(fileURLWithPath: "Training/Split/train"))
let test = MLSoundClassifier.DataSource.labeledDirectories(
    at: URL(fileURLWithPath: "Training/Split/test"))

let classifier = try MLSoundClassifier(trainingData: train)
let metrics = classifier.evaluation(on: test)

print("Train accuracy:", 1 - classifier.trainingMetrics.classificationError)
print("Validation accuracy:", 1 - classifier.validationMetrics.classificationError)
print("Held-out test accuracy (unseen uploaders):", 1 - metrics.classificationError)
print(metrics)

try classifier.write(to: URL(fileURLWithPath: "Training/HarkSounds.mlmodel"),
                     metadata: MLModelMetadata(author: "Hark",
                                               shortDescription: "Six extra outdoor sounds",
                                               version: "1"))
