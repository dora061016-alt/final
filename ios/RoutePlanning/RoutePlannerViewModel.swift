import Combine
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
    /// nil = 全部分類；有值 = 只顯示這個分類
    @Published private(set) var selectedCategoryId: Int?
    @Published private(set) var selectedPlaceIds: [Int] = []

    /// nil = 目前位置
    @Published var startPlaceId: Int?
    @Published var endChoice: EndChoice = .auto

    @Published private(set) var route: PlannedRoute?
    @Published var alertMessage: String?
    @Published private(set) var isLoading = false

    private var lastRequest: PlanRequest?

    var visiblePlaces: [Place] {
        guard let id = selectedCategoryId else { return places }
        return places.filter { $0.categoryId == id }
    }
    var selectablePlaces: [Place] { places.filter(\.selectable) }

    func load() async {
        do {
            let config: AppConfig = try await API.get("api/config")
            categories = try await API.get("api/categories")
            places = try await API.get("api/places")
            maxPlaces = config.maxPlaces
        } catch {
            alertMessage = "連不到後端：\(error.localizedDescription)"
        }
    }

    /// 按某個分類 → 只顯示那個分類；再按一次或傳 nil → 顯示全部
    func selectCategory(_ id: Int?) {
        selectedCategoryId = (selectedCategoryId == id) ? nil : id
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
