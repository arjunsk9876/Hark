//
//  ModelFactsView.swift
//  Hark
//

import SwiftUI

/// Test results shown on the Model facts screen. The section is hidden until
/// at least one real result is added here, for example
/// ("Accuracy with wind and traffic", "74%").
enum MeasuredAccuracy {
    static let results: [(test: String, result: String)] = [
        ("Hark's extra model, all sounds (unseen recordings)", "70%"),
        ("Railroad crossing bell: alerts that were right", "92%"),
        ("Jackhammer: alerts that were right", "85%"),
        ("Construction: alerts that were right", "85%"),
        ("How it was tested", "Short clips, not yet on a phone outdoors"),
    ]
}

/// Says plainly which model Hark uses, what it does with audio, the rules it
/// applies, how well it was tested, and what it cannot do.
struct ModelFactsView: View {
    private let settings = UrgencySettings.standard
    private let detectable = AudioClassifier.detectableKinds

    var body: some View {
        List {
            Section("Model") {
                Text("Apple's built-in sound classifier (SoundAnalysis, version 1), trained by Apple. Hark does not train or change it.")
                if AudioClassifier.hasCustomModel {
                    Text("Hark's own small model adds railroad crossing bell, jackhammer, and construction. It was trained on clips from Freesound, UrbanSound8K, and ESC-50, and tested on recordings from people it had not heard before. It is less accurate than Apple's, so it only alerts when it hears the sound twice in a row.")
                }
            }

            Section("Privacy") {
                Text("Everything runs on your iPhone. Hark uses no network, no accounts, and no analytics. Audio is never saved or sent. The alert log is kept in memory and is gone when the app closes.")
            }

            Section("Sounds") {
                ForEach(SoundGroup.allCases, id: \.self) { group in
                    let kinds = SoundKind.allCases.filter { $0.group == group && detectable.contains($0) }
                    if !kinds.isEmpty {
                        VStack(alignment: .leading, spacing: 4) {
                            Text(group.title).bold()
                            Text(kinds.map(\.title).joined(separator: ", "))
                        }
                    }
                }
            }

            Section("Rules") {
                Text("Every sound gets an urgency score from 0 to 1, worked out live from:")
                Text(rules)
                Text("No alert below \(format(settings.alertMinimum)). Blue below \(format(settings.mediumUrgency)), orange up to \(format(settings.highUrgency)), red above. Higher scores vibrate harder, with more pulses, more often, and stay on screen longer.")
                Text("“Getting closer” shows for moving sounds when loudness rises faster than \(format(settings.trendRate, digits: 1)) dB per second over \(Int(settings.trendWindow)) seconds.")
            }

            if !MeasuredAccuracy.results.isEmpty {
                Section("Tested accuracy") {
                    ForEach(MeasuredAccuracy.results, id: \.test) { row in
                        HStack {
                            Text(row.test)
                            Spacer()
                            Text(row.result)
                                .foregroundColor(.secondary)
                                .multilineTextAlignment(.trailing)
                        }
                        .accessibilityElement(children: .combine)
                    }
                }
            }

            Section("Limits") {
                Text("• It cannot tell which direction a sound came from.")
                Text("• Wind and traffic noise can hide sounds or cause false alerts.")
                Text("• Similar sounds get confused, such as gunshots and fireworks.")
                Text("• Vibration may be weaker or missing with the phone locked.")
                Text("• It does not recognize speech.")
                Text("• \(Copy.safetyNote)")
            }
        }
        .navigationTitle("Model facts")
    }

    private var rules: String {
        [
            ("How dangerous the sound usually is", settings.baseDangerWeight),
            ("Loudness above background noise", settings.loudnessWeight),
            ("How fast it is getting louder", settings.closingWeight),
            ("How suddenly it started", settings.suddennessWeight),
            ("How long it has lasted", settings.persistenceWeight),
            ("How sure the model is", settings.confidenceWeight),
        ]
        .map { "• \($0.0): \(Int(($0.1 * 100).rounded()))%" }
        .joined(separator: "\n")
    }

    private func format(_ value: Double, digits: Int = 2) -> String {
        String(format: "%.\(digits)f", value)
    }
}
