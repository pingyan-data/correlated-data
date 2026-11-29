import Foundation
import PDFKit
let args = CommandLine.arguments
guard args.count >= 3, let doc = PDFDocument(url: URL(fileURLWithPath: args[1])) else { print("cannot open"); exit(1) }
let maxPages = args.count > 3 ? Int(args[3])! : doc.pageCount
var out = "pages: \(doc.pageCount)\n"
for i in 0..<min(maxPages, doc.pageCount) { out += "\n===== page \(i+1)\n" + (doc.page(at: i)?.string ?? "") }
try! out.write(toFile: args[2], atomically: true, encoding: .utf8)
print("ok", doc.pageCount)
