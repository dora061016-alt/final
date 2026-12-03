// PlaceCorrectionView.swift — 更正介面（趙孔瑞屏）
//
// AI 判斷失敗、或地圖查不到的店家，讓使用者自己確認 / 修改 / 刪除。
// 使用黃子瑄後端的 API（見 backend/API說明.md「修正畫面」那段），
// 連線工具 API、分類 Category、Color(hex:) 共用 ios/RoutePlanning/APIClient.swift。
// 需要 iOS 17 以上。
//
//   GET    items?needs_input=true     待處理清單
//   PATCH  places/{id}                修改店家（給 lat/lng = 使用者在地圖上點的位置）
//   DELETE places/{id}                刪除店家（AI 抓錯）
//   POST   items/{id}/places          AI 看不出店名時，使用者自己新增
//   DELETE items/{id}                 整篇不是景點，刪掉
//
// 找位置：用 iPhone 內建的 Apple 地圖搜尋（MKLocalSearch，MapKit 內建、免費、不用金鑰），
// 用店名＋地區列出候選，使用者點一個就好；都不對再自己點地圖。

import SwiftUI
import MapKit

// MARK: - 資料（欄位對應後端，snake_case 會自動轉成 camelCase）

struct SharedPost: Decodable, Identifiable {
    let id: Int
    let url: String?
    let text: String?
    let sourceApp: String?
    let pageTitle: String?
    let pageDescription: String?
    let aiStatus: String?          // nil 還沒判斷 / ok / failed / manual
    let places: [SavedPlace]

    var displayText: String { pageDescription ?? pageTitle ?? text ?? url ?? "（沒有內文）" }
    var aiFailed: Bool { aiStatus == "failed" }
    /// 地圖查不到（not_found），或只找到大概位置（approx，只到巷弄或路段）的店家
    var placesToFix: [SavedPlace] { places.filter { $0.geoStatus == "not_found" || $0.geoStatus == "approx" } }
}

struct SavedPlace: Decodable, Identifiable {
    let id: Int
    let itemId: Int
    let name: String
    let area: String?
    let category: String?
    let address: String?
    let lat: Double?
    let lng: Double?
    let geoStatus: String?         // nil 查詢中 / ok / not_found / from_link / manual
    let openingHours: String?      // 營業時間（AI 從貼文抓的），可能是 nil

    var coordinate: CLLocationCoordinate2D? {
        guard let lat, let lng else { return nil }
        return CLLocationCoordinate2D(latitude: lat, longitude: lng)
    }
}

/// 送給後端的店家資料；nil 的欄位不會送出（PATCH 只改有給的欄位）
struct PlaceInput: Encodable {
    var name: String?
    var area: String?
    var address: String?
    var category: String?
    var lat: Double?
    var lng: Double?
    var openingHours: String?
}

private struct NewPlacesBody: Encodable {
    let aiStatus: String
    let places: [PlaceInput]
}

// MARK: - 待處理清單

struct NeedsInputListView: View {
    @State private var posts: [SharedPost] = []
    @State private var categories: [Category] = []
    @State private var errorMessage: String?
    @State private var editing: EditTarget?

    struct EditTarget: Identifiable {
        let post: SharedPost
        let place: SavedPlace?      // nil = 新增店家
        var id: String { "\(post.id)-\(place?.id ?? 0)" }
    }

    var body: some View {
        NavigationStack {
            List {
                if let errorMessage {
                    Text(errorMessage).foregroundStyle(.red)
                }
                if posts.isEmpty && errorMessage == nil {
                    ContentUnavailableView("都處理好了", systemImage: "checkmark.circle",
                                           description: Text("沒有需要確認的景點"))
                }
                ForEach(posts) { post in
                    Section {
                        Text(post.displayText).font(.footnote).foregroundStyle(.secondary).lineLimit(3)
                        if post.aiFailed {
                            Button {
                                editing = EditTarget(post: post, place: nil)
                            } label: {
                                Label("AI 看不出店名，點這裡自己輸入", systemImage: "plus.circle")
                            }
                        }
                        ForEach(post.placesToFix) { place in
                            Button {
                                editing = EditTarget(post: post, place: place)
                            } label: {
                                if place.geoStatus == "approx" {
                                    Label("\(place.name)：位置是大概的，點這裡確認", systemImage: "mappin.and.ellipse")
                                        .foregroundStyle(.orange)
                                } else {
                                    Label("\(place.name)：地圖上找不到，點這裡修正", systemImage: "mappin.slash")
                                        .foregroundStyle(.orange)
                                }
                            }
                        }
                    } header: {
                        Text(post.sourceApp ?? "貼文")
                    }
                }
            }
            .navigationTitle("待確認的景點")
            .refreshable { await load() }
            .task { await load() }
            .sheet(item: $editing) { target in
                PlaceCorrectionView(post: target.post, place: target.place, categories: categories) {
                    Task { await load() }
                }
            }
        }
    }

    private func load() async {
        do {
            posts = try await API.get("items?needs_input=true")
            if categories.isEmpty { categories = try await API.get("api/categories") }
            errorMessage = nil
        } catch {
            errorMessage = error.localizedDescription
        }
    }
}

// MARK: - 修正畫面（一家店）

struct PlaceCorrectionView: View {
    let post: SharedPost
    let place: SavedPlace?              // nil = 新增店家
    let categories: [Category]
    var onDone: () -> Void = {}

    @Environment(\.dismiss) private var dismiss
    @State private var name: String
    @State private var area: String
    @State private var category: String
    @State private var openingHours: String
    @State private var pin: CLLocationCoordinate2D?
    @State private var pickedAddress: String?          // 從 Apple 地圖候選選的地址
    @State private var candidates: [AppleMapCandidate] = []
    @State private var pickedCandidateId: String?
    @State private var isSearching = false
    @State private var camera: MapCameraPosition
    @State private var isSaving = false
    @State private var errorMessage: String?

    init(post: SharedPost, place: SavedPlace?, categories: [Category], onDone: @escaping () -> Void = {}) {
        self.post = post
        self.place = place
        self.categories = categories
        self.onDone = onDone
        _name = State(initialValue: place?.name ?? "")
        _area = State(initialValue: place?.area ?? "")
        _category = State(initialValue: place?.category ?? "其他")
        _openingHours = State(initialValue: place?.openingHours ?? "")
        _pin = State(initialValue: place?.coordinate)
        // 沒有座標時先顯示台北市中心，讓使用者自己找
        let center = place?.coordinate ?? CLLocationCoordinate2D(latitude: 25.0418, longitude: 121.5437)
        _camera = State(initialValue: .region(MKCoordinateRegion(
            center: center, latitudinalMeters: 3000, longitudinalMeters: 3000)))
    }

    private var categoryNames: [String] {
        categories.isEmpty ? ["餐廳", "咖啡廳", "拍照景點", "戶外自然", "逛街購物", "其他"] : categories.map(\.name)
    }

    private func color(of name: String) -> Color {
        categories.first { $0.name == name }.map { Color(hex: $0.color) } ?? .accentColor
    }

    private var trimmedName: String { name.trimmingCharacters(in: .whitespaces) }

    var body: some View {
        NavigationStack {
            Form {
                Section("貼文內容") {
                    Text(post.displayText).font(.footnote).foregroundStyle(.secondary).lineLimit(6)
                }

                Section("店名") {
                    TextField("例如：好滴咖啡", text: $name)
                }

                Section {
                    TextField("例如：台北市信義區", text: $area)
                } header: {
                    Text("地區")
                } footer: {
                    Text("同名的店很多，填地區才查得準")
                }

                Section {
                    TextField("例如：11:30–21:00｜週一公休", text: $openingHours, axis: .vertical)
                } header: {
                    Text("營業時間（可以不填）")
                } footer: {
                    Text(place?.openingHours?.isEmpty == false
                         ? "這是從貼文抓的，可能已經過期，有錯可以直接改"
                         : "貼文沒寫營業時間，知道的話可以自己填")
                }

                Section("分類") {
                    LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())]) {
                        ForEach(categoryNames, id: \.self) { cat in
                            let selected = category == cat
                            Button { category = cat } label: {
                                Text(cat)
                                    .frame(maxWidth: .infinity)
                                    .padding(.vertical, 10)
                                    .background(selected ? color(of: cat).opacity(0.18) : Color.clear)
                                    .overlay(RoundedRectangle(cornerRadius: 10)
                                        .stroke(selected ? color(of: cat) : .secondary.opacity(0.3)))
                            }
                            .buttonStyle(.plain)
                        }
                    }
                }

                appleMapsSection

                Section {
                    MapReader { proxy in
                        Map(position: $camera) {
                            if let pin {
                                Marker(trimmedName.isEmpty ? "位置" : trimmedName, coordinate: pin)
                                    .tint(color(of: category))
                            }
                        }
                        .onTapGesture { point in
                            if let coordinate = proxy.convert(point, from: .local) {
                                pin = coordinate
                                pickedCandidateId = nil      // 自己點的位置，不是候選
                                pickedAddress = nil
                            }
                        }
                    }
                    .frame(height: 240)
                    .listRowInsets(EdgeInsets())
                } header: {
                    Text("位置（可以不填）")
                } footer: {
                    Text(pin == nil
                         ? "點地圖標出位置；不標的話，後端會用店名和地區自動再查一次"
                         : place?.geoStatus == "approx"
                           ? "這是用地址找到的大概位置（只到巷弄或路段）。點地圖上正確的地方，或直接按儲存確認"
                           : "位置不對的話，點地圖上正確的地方")
                }

                if let errorMessage {
                    Section { Text(errorMessage).foregroundStyle(.red) }
                }

                Section {
                    if let place {
                        Button("刪除這家店（AI 抓錯了）", role: .destructive) {
                            run { try await API.delete("places/\(place.id)") }
                        }
                    } else {
                        Button("這篇不是景點，刪除貼文", role: .destructive) {
                            run { try await API.delete("items/\(post.id)") }
                        }
                    }
                }
            }
            // 店名或地區改了，停 0.5 秒後重新用 Apple 地圖搜尋
            .task(id: "\(trimmedName)|\(area)") {
                try? await Task.sleep(for: .milliseconds(500))
                guard !Task.isCancelled else { return }
                await searchAppleMaps()
            }
            .navigationTitle(place == nil ? "新增景點" : "修正景點")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("稍後再說") { dismiss() }
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button("儲存") { save() }
                        .disabled(isSaving || trimmedName.isEmpty)
                }
            }
        }
    }

    // MARK: Apple 地圖搜尋

    private var appleMapsSection: some View {
        Section {
            if isSearching {
                HStack { ProgressView(); Text("用 Apple 地圖找「\(trimmedName)」…") }
            } else if trimmedName.isEmpty {
                Text("先填店名，就會自動在 Apple 地圖上找").foregroundStyle(.secondary)
            } else if candidates.isEmpty {
                Text("Apple 地圖找不到，試試改店名（例如去掉分店名）、填地區，或在下面地圖上自己點")
                    .foregroundStyle(.secondary)
            }
            ForEach(candidates) { candidate in
                Button { pick(candidate) } label: {
                    HStack {
                        VStack(alignment: .leading, spacing: 2) {
                            Text(candidate.name).foregroundStyle(.primary)
                            if let address = candidate.address {
                                Text(address).font(.caption).foregroundStyle(.secondary)
                            }
                        }
                        Spacer()
                        Image(systemName: pickedCandidateId == candidate.id ? "checkmark.circle.fill" : "circle")
                            .foregroundStyle(pickedCandidateId == candidate.id ? Color.accentColor : .secondary)
                    }
                }
            }
        } header: {
            Text("Apple 地圖找到的地點")
        } footer: {
            Text("點一個正確的，再按右上角「儲存」")
        }
    }

    private func pick(_ candidate: AppleMapCandidate) {
        pickedCandidateId = candidate.id
        pin = candidate.coordinate
        pickedAddress = candidate.address
        camera = .region(MKCoordinateRegion(center: candidate.coordinate,
                                            latitudinalMeters: 800, longitudinalMeters: 800))
    }

    private func searchAppleMaps() async {
        guard !trimmedName.isEmpty else { candidates = []; return }
        isSearching = true
        defer { isSearching = false }
        let areaValue = area.trimmingCharacters(in: .whitespaces)
        // 先用「店名 地區」，找不到再只用店名
        var found: [AppleMapCandidate] = []
        if !areaValue.isEmpty { found = await AppleMaps.search("\(trimmedName) \(areaValue)") }
        if found.isEmpty { found = await AppleMaps.search(trimmedName) }
        candidates = found
    }

    private var hoursOrNil: String? {
        let value = openingHours.trimmingCharacters(in: .whitespacesAndNewlines)
        return value.isEmpty ? nil : value
    }

    private func save() {
        let areaValue = area.trimmingCharacters(in: .whitespaces)
        if let place {
            // 只送有改的欄位；改了店名或地區、又沒標位置 → 後端會自動重查座標
            var body = PlaceInput()
            if trimmedName != place.name { body.name = trimmedName }
            if areaValue != (place.area ?? "") { body.area = areaValue }
            if category != place.category { body.category = category }
            let hoursValue = openingHours.trimmingCharacters(in: .whitespacesAndNewlines)
            if hoursValue != (place.openingHours ?? "") { body.openingHours = hoursValue }
            // 大概位置（approx）：使用者按儲存就代表確認位置，一定要送座標，後端才會改成 manual
            if let pin, place.geoStatus == "approx" || pin.latitude != place.lat || pin.longitude != place.lng {
                body.lat = pin.latitude
                body.lng = pin.longitude
                body.address = pickedAddress     // 選了 Apple 地圖的候選，順便存它的地址
            }
            run { let _: SavedPlace = try await API.patch("places/\(place.id)", body: body) }
        } else {
            let input = PlaceInput(name: trimmedName, area: areaValue.isEmpty ? nil : areaValue,
                                   address: pickedAddress,
                                   category: category, lat: pin?.latitude, lng: pin?.longitude,
                                   openingHours: hoursOrNil)
            run {
                let _: SharedPost = try await API.post("items/\(post.id)/places",
                                                       body: NewPlacesBody(aiStatus: "manual", places: [input]))
            }
        }
    }

    private func run(_ action: @escaping () async throws -> Void) {
        isSaving = true
        errorMessage = nil
        Task {
            do {
                try await action()
                onDone()
                dismiss()
            } catch {
                errorMessage = error.localizedDescription
            }
            isSaving = false
        }
    }
}

// MARK: - Apple 地圖搜尋（MKLocalSearch）

struct AppleMapCandidate: Identifiable {
    let id: String
    let name: String
    let address: String?
    let coordinate: CLLocationCoordinate2D
}

enum AppleMaps {
    /// 整個台灣的範圍，讓 Apple 地圖優先找台灣的地點
    private static let taiwan = MKCoordinateRegion(
        center: CLLocationCoordinate2D(latitude: 23.7, longitude: 121.0),
        span: MKCoordinateSpan(latitudeDelta: 4.0, longitudeDelta: 3.0))

    /// 用一段文字（店名＋地區）找地點，最多回傳 5 個；出錯或找不到就回傳空陣列
    static func search(_ query: String, limit: Int = 5) async -> [AppleMapCandidate] {
        let request = MKLocalSearch.Request()
        request.naturalLanguageQuery = query
        request.region = taiwan
        request.resultTypes = [.pointOfInterest, .address]
        guard let response = try? await MKLocalSearch(request: request).start() else { return [] }
        return response.mapItems.prefix(limit).enumerated().map { index, item in
            let placemark = item.placemark
            return AppleMapCandidate(
                id: "\(index)-\(placemark.coordinate.latitude),\(placemark.coordinate.longitude)",
                name: item.name ?? query,
                address: placemark.title,
                coordinate: placemark.coordinate)
        }
    }
}

#Preview("待處理清單") {
    NeedsInputListView()
}
