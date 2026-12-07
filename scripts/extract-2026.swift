import Foundation
import PDFKit

// The printed 2026 calendar has six month columns per page and one row per day.
let document = PDFDocument(url: URL(fileURLWithPath: CommandLine.arguments[1]))!
let destination = URL(fileURLWithPath: CommandLine.arguments[2], isDirectory: true)
let calendar = Calendar(identifier: .iso8601)

func writeJSON<T: Encodable>(_ value: T, file: String) throws {
    let encoder = JSONEncoder()
    encoder.outputFormatting = [.sortedKeys]
    try encoder.encode(value).write(to: destination.appendingPathComponent(file))
}

var streets = [String: [String]]()
let streetPage = document.page(at: 2)!.string!
for line in streetPage.components(separatedBy: .newlines) {
    let parts = line.split(whereSeparator: { $0.isWhitespace })
    let codes = parts.suffix(3).map(String.init)
    guard parts.count >= 4, codes[0].range(of: "^[A-N]$", options: .regularExpression) != nil,
          Int(codes[1]) != nil, Int(codes[2]) != nil else { continue }
    let name = parts.dropLast(3).joined(separator: " ")
    precondition(streets[name] == nil, "Doppelter Straßeneintrag: \(name)")
    streets[name] = codes
}

var routes = [String: [String: [String]]]()
for month in 1...12 {
    let page = document.page(at: (month - 1) / 6)!
    let first = calendar.date(from: DateComponents(year: 2026, month: month, day: 1))!
    for day in calendar.range(of: .day, in: .month, for: first)! {
        let date = calendar.date(byAdding: .day, value: day - 1, to: first)!
        let isoDate = String(format: "2026-%02d-%02d", month, day)
        let x = Double((month - 1) % 6) * 111.68
        let row = Double(day - 1) * 16.755 + (month <= 6 ? 66.7 : 66.0)
        func cell(_ left: Double, _ right: Double) -> String {
            let rect = CGRect(x: x + left, y: page.bounds(for: .mediaBox).height - row - 6,
                              width: right - left, height: 12)
            return (page.selection(for: rect)?.string ?? "").filter { !$0.isWhitespace }
        }
        let letters = cell(58, 100)
        if letters.range(of: "^[A-N]+$", options: .regularExpression) != nil {
            let week = calendar.component(.weekOfYear, from: date)
            let kind = week.isMultiple(of: 2) ? "Biogut" : "Restabfall"
            for letter in letters {
                routes[kind, default: [:]][String(letter), default: []].append(isoDate)
            }
        }
        for (kind, code) in [("Wertstoffe", cell(118, 127)), ("Papier", cell(129, 137))] {
            if Int(code) != nil {
                routes[kind, default: [:]][code, default: []].append(isoDate)
            }
        }
    }
}
try writeJSON(streets, file: "strassen.json")
try writeJSON(routes, file: "touren.json")
