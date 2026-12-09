// ShareViewController.swift — 分享選單（Share Extension）
//
// 在 IG、脆（Threads）、Safari、Google 地圖按「分享」→ 選我們的 App →
// 把連結（和文字）送到後端 POST /import → 後端讀貼文內文 → AI 自動整理店名、分類、營業時間。
//
// 這是一個「Share Extension」target，不是主 App：建立方式見同資料夾的 README.md。
// 連線共用主 App 的 ios/RoutePlanning/APIClient.swift（要在 Xcode 把它也勾進這個 target），
// 所以後端 IP 只要在 APIClient.swift 改一個地方。
//
// 不用 App Groups，所以免費的 Personal Team 帳號也能裝。

import SwiftUI
import UIKit
import UniformTypeIdentifiers

// MARK: - 入口（Info.plist 的 NSExtensionPrincipalClass 指到這裡）

final class ShareViewController: UIViewController {

    private lazy var model = ShareModel { [weak self] in
        self?.extensionContext?.completeRequest(returningItems: nil)
    }

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = .clear

        // 用 SwiftUI 畫畫面
        let host = UIHostingController(rootView: ShareView(model: model))
        host.view.backgroundColor = .clear
        addChild(host)
        host.view.frame = view.bounds
        host.view.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        view.addSubview(host.view)
        host.didMove(toParent: self)

        let items = extensionContext?.inputItems as? [NSExtensionItem] ?? []
        Task { await model.start(items: items) }
    }
}

// MARK: - 送給後端的資料（欄位對應後端 SharedItem，sourceApp 會自動轉成 source_app）

struct ImportBody: Encodable {
    let url: String?
    let text: String?
    let sourceApp: String?
}

/// POST /import 的回應：status = "saved"（新存的）或 "already_saved"（之前存過）
struct ImportResult: Decodable {
    let id: Int
    let status: String
}

// MARK: - 從分享的內容裡拿出連結和文字

enum SharedContent {

    /// 讀分享進來的東西：連結（IG、脆都是分享連結）＋文字（有些 App 會一起附上）
    static func read(_ items: [NSExtensionItem]) async -> (url: String?, text: String?) {
        var url: URL?
        var texts: [String] = []

        for item in items {
            if let text = item.attributedContentText?.string { texts.append(text) }
            for provider in item.attachments ?? [] {
                if url == nil, provider.hasItemConformingToTypeIdentifier(UTType.url.identifier),
                   let found = try? await provider.loadItem(forTypeIdentifier: UTType.url.identifier) as? URL,
                   !found.isFileURL {
                    url = found
                    continue
                }
                if provider.hasItemConformingToTypeIdentifier(UTType.plainText.identifier),
                   let text = try? await provider.loadItem(forTypeIdentifier: UTType.plainText.identifier) as? String {
                    texts.append(text)
                }
            }
        }

        // 沒有附連結，但文字裡有網址（有些 App 把連結當文字分享）
        if url == nil { url = texts.lazy.compactMap(firstURL(in:)).first }

        // 文字只是網址本身的話就不用再送一次
        let urlString = url?.absoluteString
        let text = texts
            .map { $0.trimmingCharacters(in: .whitespacesAndNewlines) }
            .filter { !$0.isEmpty && $0 != urlString }
            .reduce(into: [String]()) { if !$0.contains($1) { $0.append($1) } }   // 去掉重複
            .joined(separator: "\n")

        return (urlString, text.isEmpty ? nil : text)
    }

    /// 看網址判斷是從哪個 App 分享的（後端存在 source_app，待確認頁會顯示）
    static func sourceApp(for url: String?) -> String? {
        guard let host = url.flatMap({ URL(string: $0)?.host?.lowercased() }) else { return nil }
        if host.hasSuffix("instagram.com") { return "instagram" }
        if host.hasSuffix("threads.net") || host.hasSuffix("threads.com") { return "threads" }
        if host.contains("google.") || host.hasSuffix("goo.gl") { return "google_maps" }
        if host.hasSuffix("facebook.com") || host.hasSuffix("fb.com") { return "facebook" }
        return "web"
    }

    private static func firstURL(in text: String) -> URL? {
        let detector = try? NSDataDetector(types: NSTextCheckingResult.CheckingType.link.rawValue)
        let range = NSRange(text.startIndex..., in: text)
        return detector?.firstMatch(in: text, options: [], range: range)?.url
    }
}

// MARK: - 畫面狀態

@MainActor
final class ShareModel: ObservableObject {

    enum State {
        case working
        case saved(alreadySaved: Bool)
        case failed(String)
        case nothingToSave
    }

    @Published private(set) var state: State = .working
    private var body: ImportBody?
    let close: () -> Void

    init(close: @escaping () -> Void) {
        self.close = close
    }

    func start(items: [NSExtensionItem]) async {
        let shared = await SharedContent.read(items)
        guard shared.url != nil || shared.text != nil else {
            state = .nothingToSave
            return
        }
        body = ImportBody(url: shared.url, text: shared.text, sourceApp: SharedContent.sourceApp(for: shared.url))
        await send()
    }

    func send() async {
        guard let body else { return }
        state = .working
        do {
            let result: ImportResult = try await API.post("import", body: body)
            state = .saved(alreadySaved: result.status == "already_saved")
            try? await Task.sleep(for: .seconds(1.5))   // 讓使用者看到「已存到收藏」再自動關掉
            close()
        } catch let error as URLError {
            state = .failed("連不到後端（\(error.localizedDescription)）。請確認後端有開、手機和電腦在同一個網路。")
        } catch {
            state = .failed(error.localizedDescription)
        }
    }
}

// MARK: - 畫面

struct ShareView: View {
    @ObservedObject var model: ShareModel

    var body: some View {
        ZStack {
            Color.black.opacity(0.25).ignoresSafeArea()
            VStack(spacing: 14) {
                content
            }
            .padding(24)
            .frame(maxWidth: 320)
            .background(.regularMaterial, in: RoundedRectangle(cornerRadius: 20))
            .padding()
        }
    }

    @ViewBuilder
    private var content: some View {
        switch model.state {
        case .working:
            ProgressView().controlSize(.large)
            Text("存到收藏中…").font(.headline)

        case .saved(let alreadySaved):
            Image(systemName: alreadySaved ? "bookmark.circle.fill" : "checkmark.circle.fill")
                .font(.system(size: 48))
                .foregroundStyle(.green)
            Text(alreadySaved ? "這篇之前存過了" : "已存到收藏").font(.headline)
            Text(alreadySaved ? "打開 App 的地圖就看得到" : "AI 正在整理店名、分類和營業時間，等一下打開 App 就看得到")
                .font(.subheadline)
                .foregroundStyle(.secondary)
                .multilineTextAlignment(.center)

        case .failed(let message):
            Image(systemName: "wifi.exclamationmark")
                .font(.system(size: 44))
                .foregroundStyle(.orange)
            Text("沒有存成功").font(.headline)
            Text(message)
                .font(.subheadline)
                .foregroundStyle(.secondary)
                .multilineTextAlignment(.center)
            HStack {
                Button("取消") { model.close() }
                    .buttonStyle(.bordered)
                Button("再試一次") { Task { await model.send() } }
                    .buttonStyle(.borderedProminent)
            }

        case .nothingToSave:
            Image(systemName: "link.badge.plus")
                .font(.system(size: 44))
                .foregroundStyle(.secondary)
            Text("這個分享沒有連結或文字").font(.headline)
            Text("請從貼文的「分享」→「複製連結」或「分享到…」再試一次")
                .font(.subheadline)
                .foregroundStyle(.secondary)
                .multilineTextAlignment(.center)
            Button("關閉") { model.close() }
                .buttonStyle(.bordered)
        }
    }
}
