import SwiftUI
import CoreLocation

/// 畫面狀態。排序、檢查、連結產生都在 Python 後端，這裡只負責呼叫 API。
@MainActor
final class RoutePlannerViewModel: ObservableObject {

    enum EndChoice: Hashable {
        case auto, returnToStart, place(Int)
    }

    @Published private(set) var categories: [Category] = []
    @Published private(set) var places: [Place] = []
    @Published private(set) var maxPlaces = 8
    @Published var visibleCategoryIds: Set<Int> = []
    @Published private(set) var selectedPlaceIds: [Int] = []

    /// nil = 目前位置
    @Published var startPlaceId: Int?
    @Published var endChoice: EndChoice = .auto

    @Published private(set) var route: PlannedRoute?
    @Published var alertMessage: String?
    @Published private(set) var isLoading = false

    /// 搜尋框的文字（店名、地址、分類）
    @Published var searchText = ""

    private var lastRequest: PlanRequest?

    /// 後端搜尋結果：店家 id → (排名, 為什麼找到)。nil = 沒在搜尋，或後端連不到改用本機比對
    @Published private(set) var searchHits: [Int: (rank: Int, reason: String)]?

    /// 地圖和清單顯示的店家：分類有勾 ＋ 符合搜尋（有搜尋時照相關程度排序）
    var visiblePlaces: [Place] {
        let shown = places.filter { visibleCategoryIds.contains($0.categoryId) }
        guard !searchText.trimmingCharacters(in: .whitespaces).isEmpty else { return shown }
        if let hits = searchHits {
            return shown.filter { hits[$0.id] != nil }.sorted { hits[$0.id]!.rank < hits[$1.id]!.rank }
        }
        return shown.filter(matchesSearch)
    }

    /// 清單上顯示「為什麼找到這家」，例如「貼文提到「刺身」（和「生魚片」相關）」
    func matchReason(for place: Place) -> String? {
        searchHits?[place.id]?.reason
    }

    /// 搜尋：交給後端（會看貼文內文、相關詞，例如 生魚片 → 刺身、漁港）
    func search() async {
        let query = searchText.trimmingCharacters(in: .whitespaces)
        guard !query.isEmpty else { searchHits = nil; return }
        var components = URLComponents()
        components.path = "api/places/search"
        components.queryItems = [URLQueryItem(name: "q", value: query)]
        do {
            let results: [SearchResult] = try await API.get(components.string!)
            guard query == searchText.trimmingCharacters(in: .whitespaces) else { return }  // 使用者已經改字了
            searchHits = Dictionary(uniqueKeysWithValues: results.enumerated().map {
                ($1.id, (rank: $0, reason: $1.matchReason))
            })
        } catch {
            searchHits = nil   // 後端連不到：退回只比對店名、地址、分類
        }
    }

    /// 本機比對（後端連不到時用）：每個關鍵字都要出現在店名、地址或分類；不分大小寫，台／臺 視為一樣
    private func matchesSearch(_ place: Place) -> Bool {
        let keywords = Self.normalize(searchText).split(separator: " ").map(String.init)
        guard !keywords.isEmpty else { return true }
        let haystack = Self.normalize([place.name, place.address ?? "", place.categoryName ?? ""].joined(separator: " "))
        return keywords.allSatisfy { haystack.contains($0) }
    }

    private static func normalize(_ text: String) -> String {
        text.folding(options: [.caseInsensitive, .diacriticInsensitive, .widthInsensitive], locale: nil)
            .replacingOccurrences(of: "臺", with: "台")
            .trimmingCharacters(in: .whitespaces)
    }
    var selectablePlaces: [Place] { places.filter(\.selectable) }

    func load() async {
        do {
            let config: AppConfig = try await API.get("api/config")
            categories = try await API.get("api/categories")
            places = try await API.get("api/places")
            maxPlaces = config.maxPlaces
            // 第一次載入才全選；下拉重新整理時保留使用者勾的分類
            if visibleCategoryIds.isEmpty { visibleCategoryIds = Set(categories.map(\.id)) }
            // 重新整理後，已經被刪掉的店家不要留在「已選」裡
            let ids = Set(places.map(\.id))
            selectedPlaceIds.removeAll { !ids.contains($0) }
            await search()   // 有新店家時，搜尋結果也更新
        } catch {
            alertMessage = "連不到後端：\(error.localizedDescription)"
        }
    }

    func toggleCategory(_ category: Category) {
        if visibleCategoryIds.remove(category.id) == nil { visibleCategoryIds.insert(category.id) }
    }

    func toggleSelection(_ place: Place) {
        if let index = selectedPlaceIds.firstIndex(of: place.id) {
            selectedPlaceIds.remove(at: index)
        } else if !place.selectable {
            alertMessage = "「\(place.name)」\(place.note ?? "目前不能加入路線")"
        } else if selectedPlaceIds.count >= maxPlaces {
            alertMessage = "一次最多只能選 \(maxPlaces) 個地點。"
        } else {
            selectedPlaceIds.append(place.id)
        }
    }

    /// 規劃路線，成功回傳 true
    func plan(currentLocation: CLLocationCoordinate2D?) async -> Bool {
        let start: Endpoint
        if let startPlaceId {
            start = Endpoint(type: "place", placeId: startPlaceId)
        } else if let currentLocation {
            start = Endpoint(type: "current_location",
                             latitude: currentLocation.latitude, longitude: currentLocation.longitude)
        } else {
            alertMessage = "還抓不到目前位置，請確認已開啟定位，或改選一個地點當起點。"
            return false
        }

        let end: Endpoint = switch endChoice {
        case .auto: Endpoint(type: "auto")
        case .returnToStart: Endpoint(type: "return_to_start")
        case .place(let id): Endpoint(type: "place", placeId: id)
        }

        return await send(PlanRequest(start: start, end: end, placeIds: selectedPlaceIds, optimize: true))
    }

    /// 手動拖曳後，照新順序請後端重新計算距離
    func moveStops(from source: IndexSet, to destination: Int) {
        guard var request = lastRequest, var ids = route?.stopPlaceIds else { return }
        ids.move(fromOffsets: source, toOffset: destination)
        request.placeIds = ids
        request.optimize = false
        Task { await send(request) }
    }

    /// 回復成最短順序
    func resetToOptimalOrder() {
        guard var request = lastRequest else { return }
        request.optimize = true
        Task { await send(request) }
    }

    @discardableResult
    private func send(_ request: PlanRequest) async -> Bool {
        isLoading = true
        defer { isLoading = false }
        do {
            route = try await API.post("api/routes/plan", body: request)
            lastRequest = request
            return true
        } catch {
            alertMessage = error.localizedDescription
            return false
        }
    }
}
