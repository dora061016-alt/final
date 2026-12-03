import SwiftUI
import CoreLocation

// MARK: - 連線到 Python 後端

enum API {
    /// 8000 = finalproject1.py，路線規劃（/api/...）已經掛在上面，更正畫面的 /items、/places 也在這裡。
    /// 只單獨測路線規劃（backend/app 開在 8001）時才改成 8001。
    #if targetEnvironment(simulator)
    /// 模擬器跟後端在同一台 Mac：127.0.0.1
    static var baseURL = URL(string: "http://127.0.0.1:8000")!
    #else
    /// 真的 iPhone：⚠️ 改成執行後端那台 Mac 的區網 IP（系統設定 → Wi-Fi → 詳細資訊 → IP 位址）
    /// 手機和 Mac 要連同一個 Wi-Fi，後端要用 --host 0.0.0.0 啟動
    static var baseURL = URL(string: "http://192.168.1.10:8000")!
    #endif

    /// path 可以帶查詢參數，例如 "items?needs_input=true"
    static func url(_ path: String) -> URL {
        URL(string: path, relativeTo: baseURL)!.absoluteURL
    }

    static func get<T: Decodable>(_ path: String) async throws -> T {
        try await send(URLRequest(url: url(path)))
    }

    static func post<T: Decodable>(_ path: String, body: some Encodable) async throws -> T {
        try await send(jsonRequest("POST", path, body: body))
    }

    static func patch<T: Decodable>(_ path: String, body: some Encodable) async throws -> T {
        try await send(jsonRequest("PATCH", path, body: body))
    }

    static func delete(_ path: String) async throws {
        var request = URLRequest(url: url(path))
        request.httpMethod = "DELETE"
        _ = try await perform(request)
    }

    private static func jsonRequest(_ method: String, _ path: String, body: some Encodable) throws -> URLRequest {
        var request = URLRequest(url: url(path))
        request.httpMethod = method
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.httpBody = try encoder.encode(body)
        return request
    }

    private static func send<T: Decodable>(_ request: URLRequest) async throws -> T {
        try decoder.decode(T.self, from: try await perform(request))
    }

    private static func perform(_ request: URLRequest) async throws -> Data {
        let (data, response) = try await URLSession.shared.data(for: request)
        guard let http = response as? HTTPURLResponse, (200..<300).contains(http.statusCode) else {
            // 後端錯誤格式：{"detail": "給使用者看的訊息"}
            let message = (try? decoder.decode(ErrorBody.self, from: data))?.detail
            throw APIError(message: message ?? "伺服器發生錯誤，請稍後再試。")
        }
        return data
    }

    private struct ErrorBody: Decodable { let detail: String }

    private static let decoder: JSONDecoder = {
        let decoder = JSONDecoder()
        decoder.keyDecodingStrategy = .convertFromSnakeCase
        return decoder
    }()

    private static let encoder: JSONEncoder = {
        let encoder = JSONEncoder()
        encoder.keyEncodingStrategy = .convertToSnakeCase
        return encoder
    }()
}

struct APIError: LocalizedError {
    let message: String
    var errorDescription: String? { message }
}

// MARK: - 後端回傳的資料（欄位定義見 backend/app/models.py）

struct AppConfig: Decodable {
    let maxPlaces: Int
}

struct Category: Decodable, Identifiable, Hashable {
    let id: Int
    let name: String
    let color: String
}

struct Place: Decodable, Identifiable, Hashable {
    let id: Int
    let name: String
    let categoryId: Int
    let categoryName: String?     // 「咖啡廳」，給搜尋用
    let latitude: Double?
    let longitude: Double?
    let address: String?
    let color: String
    let selectable: Bool
    let note: String?
    let openingHours: String?     // 營業時間（從貼文抓的），例如「11:30–21:00｜週一公休」；沒寫是 nil

    var coordinate: CLLocationCoordinate2D? {
        guard let latitude, let longitude else { return nil }
        return CLLocationCoordinate2D(latitude: latitude, longitude: longitude)
    }
}

/// GET /api/places/search 的結果（其他欄位跟 Place 一樣，這裡只拿需要的）
struct SearchResult: Decodable {
    let id: Int
    let score: Double
    let matchReason: String
}

struct PlannedRoute: Decodable {
    let points: [RoutePoint]
    let stopPlaceIds: [Int]
    let stopCount: Int
    let totalDistanceText: String
    let googleMapsLinks: [MapLink]
    let notes: [String]

    var start: RoutePoint? { points.first { $0.kind == "start" } }
    var stops: [RoutePoint] { points.filter { $0.kind == "stop" } }
    var end: RoutePoint? { points.first { $0.kind == "end" } }
}

struct RoutePoint: Decodable, Identifiable {
    let id: String
    let name: String
    let latitude: Double
    let longitude: Double
    let kind: String          // "start" | "stop" | "end"
    let label: String         // 起、1、2…、終
    let color: String
    let distanceText: String?
    let navigationUrl: String?
    let showOnMap: Bool

    var coordinate: CLLocationCoordinate2D {
        CLLocationCoordinate2D(latitude: latitude, longitude: longitude)
    }
}

struct MapLink: Decodable, Hashable {
    let title: String
    let url: String
}

// MARK: - 送給後端的請求

struct Endpoint: Encodable, Hashable {
    let type: String          // 起點："current_location" | "place"；終點："auto" | "return_to_start" | "place"
    var latitude: Double? = nil
    var longitude: Double? = nil
    var placeId: Int? = nil
}

struct PlanRequest: Encodable {
    let start: Endpoint
    let end: Endpoint
    var placeIds: [Int]
    var optimize: Bool
}

// MARK: - 用 "#RRGGBB" 建立顏色

extension Color {
    init(hex: String) {
        var value: UInt64 = 0
        Scanner(string: hex.trimmingCharacters(in: CharacterSet(charactersIn: "# "))).scanHexInt64(&value)
        self.init(red: Double((value >> 16) & 0xFF) / 255,
                  green: Double((value >> 8) & 0xFF) / 255,
                  blue: Double(value & 0xFF) / 255)
    }
}
