// C2 用：把审计报告 PDF 转成文本，便于查找 Scope、commit、文件哈希和发现列表。
// 只依赖 macOS 自带的 PDFKit，不用装别的工具。
//
// 用法：swift 工作流/scripts/pdf_text.swift <报告.pdf> [起始页] [结束页] > 报告.txt
//
// 注意：PDF 的文本层可能断字、断行，表格里的长哈希常被拆成两段，中间还会夹着文件名的片段。
// 抄写哈希时对照原页面拼接，连字 "ﬀ" 要写成 "ff"。
import Foundation
import PDFKit

let args = CommandLine.arguments
guard args.count >= 2, let doc = PDFDocument(url: URL(fileURLWithPath: args[1])) else {
    FileHandle.standardError.write("打不开 PDF\n".data(using: .utf8)!)
    exit(1)
}
let first = args.count > 2 ? Int(args[2]) ?? 1 : 1
let last = args.count > 3 ? Int(args[3]) ?? doc.pageCount : doc.pageCount
print("PAGES \(doc.pageCount)")
for i in (first - 1)..<min(last, doc.pageCount) {
    print("=== PAGE \(i + 1)")
    print(doc.page(at: i)?.string ?? "")
}
