// PlaceCorrectionView.swift
// 更正介面:使用者確認 / 修改 / 刪除 AI 擷取的地點。需要 iOS 17 以上。
// 使用 SavedPlacesMapView.swift 裡的 Place / Location / allCategories。
// 後端 API 見 api.py。

import SwiftUI
import MapKit

// MARK: - API 呼叫

struct CorrectionAPI {
    /// 後端網址:模擬器連本機用 127.0.0.1;實機要換成電腦的區網 IP 或正式網址
    var baseURL = URL(string: "http://127.0.0.1:8000")!

    struct LocationBody: Encodable {
        let lat: Double
        let lng: Double
        let formattedAddress: String?
    }

    struct CorrectionBody: Encodable {
        var name: String?
        var branch: String?
        var category: String?
        var tags: [String]?
        var location: LocationBody?
    }

    private func send(_ method: String, _ path: String, body: Encodable? = nil) async throws -> ProcessedPost {
        var request = URLRequest(url: baseURL.appending(path: path))
        request.httpMethod = method
        if let body {
            let encoder = JSONEncoder()
            encoder.keyEncodingStrategy = .convertToSnakeCase
            request.setValue("application/json", forHTTPHeaderField: "Content-Type")
            request.httpBody = try encoder.encode(body)
        }
        let (data, response) = try await URLSession.shared.data(for: request)
        guard let http = response as? HTTPURLResponse, http.statusCode == 200 else {
            // 後端錯誤訊息在 {"detail": "..."}
            let detail = (try? JSONDecoder().decode([String: String].self, from: data))?["detail"]
            throw NSError(domain: "API", code: 0, userInfo: [NSLocalizedDescriptionKey: detail ?? "伺服器錯誤"])
        }
        return try ProcessedPostDecoder.decode(data)
    }

    func confirm(postId: String, index: Int) async throws -> ProcessedPost {
        try await send("POST", "posts/\(postId)/places/\(index)/confirm")
    }

    func correct(postId: String, index: Int, body: CorrectionBody) async throws -> ProcessedPost {
        try await send("PATCH", "posts/\(postId)/places/\(index)", body: body)
    }

    func remove(postId: String, index: Int) async throws -> ProcessedPost {
        try await send("DELETE", "posts/\(postId)/places/\(index)")
    }
}

// MARK: - 更正畫面

struct PlaceCorrectionView: View {
    let postId: String
    let placeIndex: Int
    let original: Place
    var api = CorrectionAPI()
    var onDone: (ProcessedPost) -> Void = { _ in }

    @Environment(\.dismiss) private var dismiss
    @State private var name: String
    @State private var category: String
    @State private var tagsText: String
    @State private var pin: CLLocationCoordinate2D?
    @State private var camera: MapCameraPosition
    @State private var isSaving = false
    @State private var errorMessage: String?

    init(postId: String, placeIndex: Int, place: Place,
         api: CorrectionAPI = CorrectionAPI(), onDone: @escaping (ProcessedPost) -> Void = { _ in }) {
        self.postId = postId
        self.placeIndex = placeIndex
        self.original = place
        self.api = api
        self.onDone = onDone
        _name = State(initialValue: place.name)
        _category = State(initialValue: place.category)
        _tagsText = State(initialValue: place.tags.joined(separator: " "))
        _pin = State(initialValue: place.coordinate)
        // 沒有座標時先顯示台北市中心
        let center = place.coordinate ?? CLLocationCoordinate2D(latitude: 25.0418, longitude: 121.5437)
        _camera = State(initialValue: .region(MKCoordinateRegion(
            center: center, latitudinalMeters: 1500, longitudinalMeters: 1500)))
    }

    private var tags: [String] {
        tagsText.split(whereSeparator: { $0 == " " || $0 == "," || $0 == "、" }).map(String.init)
    }

    private var hasChanges: Bool {
        name != original.name || category != original.category || tags != original.tags
            || pin?.latitude != original.coordinate?.latitude
            || pin?.longitude != original.coordinate?.longitude
    }

    var body: some View {
        NavigationStack {
            Form {
                // 為什麼需要確認
                if !original.reviewReasons.isEmpty {
                    Section {
                        ForEach(original.reviewReasons, id: \.self) { reason in
                            Label(reason, systemImage: "exclamationmark.triangle.fill")
                                .foregroundStyle(.orange)
                        }
                    }
                }

                Section("店名") {
                    TextField("店名", text: $name)
                }

                Section("分類") {
                    LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())]) {
                        ForEach(allCategories, id: \.self) { cat in
                            Button {
                                category = cat
                            } label: {
                                Text(cat)
                                    .frame(maxWidth: .infinity)
                                    .padding(.vertical, 10)
                                    .background(category == cat ? Color.accentColor.opacity(0.2) : Color.clear)
                                    .overlay(RoundedRectangle(cornerRadius: 10)
                                        .stroke(category == cat ? Color.accentColor : .secondary.opacity(0.3)))
                            }
                            .buttonStyle(.plain)
                        }
                    }
                }

                Section("標籤(用空白分開)") {
                    TextField("例:不限時 插座", text: $tagsText)
                }

                Section {
                    MapReader { proxy in
                        Map(position: $camera) {
                            if let pin {
                                Marker(name, coordinate: pin).tint(.orange)
                            }
                        }
                        .onTapGesture { point in
                            if let coordinate = proxy.convert(point, from: .local) {
                                pin = coordinate
                            }
                        }
                    }
                    .frame(height: 240)
                    .listRowInsets(EdgeInsets())
                } header: {
                    Text("位置")
                } footer: {
                    Text(pin == nil ? "地圖上找不到這個地點,請點地圖標出位置" : "位置不對的話,點地圖上正確的地方")
                }

                if let errorMessage {
                    Section { Text(errorMessage).foregroundStyle(.red) }
                }

                Section {
                    Button("刪除這個地點(AI 抓錯了)", role: .destructive) {
                        save { try await api.remove(postId: postId, index: placeIndex) }
                    }
                }
            }
            .navigationTitle("確認景點")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("稍後再說") { dismiss() }
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button(hasChanges ? "儲存" : "確認無誤") { saveOrConfirm() }
                        .disabled(isSaving || name.trimmingCharacters(in: .whitespaces).isEmpty || pin == nil)
                }
            }
        }
    }

    private func saveOrConfirm() {
        guard hasChanges else {
            save { try await api.confirm(postId: postId, index: placeIndex) }
            return
        }
        // 只送有改的欄位
        var body = CorrectionAPI.CorrectionBody()
        if name != original.name { body.name = name }
        if category != original.category { body.category = category }
        if tags != original.tags { body.tags = tags }
        if let pin, pin.latitude != original.coordinate?.latitude || pin.longitude != original.coordinate?.longitude {
            body.location = .init(lat: pin.latitude, lng: pin.longitude, formattedAddress: nil)
        }
        save { try await api.correct(postId: postId, index: placeIndex, body: body) }
    }

    private func save(_ action: @escaping () async throws -> ProcessedPost) {
        isSaving = true
        errorMessage = nil
        Task {
            do {
                let updated = try await action()
                onDone(updated)
                dismiss()
            } catch {
                errorMessage = error.localizedDescription
            }
            isSaving = false
        }
    }
}

#Preview {
    let place = Place(
        name: "好滴咖啡 Drip Cafe", branch: "信義店", category: "咖啡廳",
        tags: ["不限時", "插座"],
        location: Location(lat: 25.0410057, lng: 121.5728413,
                           formattedAddress: "忠孝東路五段, 信義區, 臺北市", placeId: nil),
        confidence: 0.48, needsReview: true,
        reviewReasons: ["地圖結果名稱「忠孝東路五段」與擷取的店名不太一致"],
        userConfirmed: nil
    )
    return PlaceCorrectionView(postId: "sample_001", placeIndex: 0, place: place)
}
