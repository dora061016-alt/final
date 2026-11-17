// SavedPlacesMapView.swift
// 把 catogorization.py 產生的 data/processed/places/*.json 顯示在 Apple 地圖上。
// 需要 iOS 17 以上(使用 SwiftUI 的 Map { Marker } 寫法)。
// JSON 格式定義見 contract/processed_post.schema.json

import SwiftUI
import MapKit

// MARK: - 資料模型(對應 processed JSON)

struct ProcessedPost: Codable {
    let postId: String
    let sourceUrl: String?
    let status: String          // "ok" | "needs_review" | "no_place"
    let places: [Place]
}

struct Place: Codable, Identifiable {
    let name: String
    let branch: String?
    let category: String        // 咖啡廳 / 餐廳 / 拍照景點 / 逛街購物 / 戶外自然 / 其他
    let tags: [String]
    let location: Location?     // 地圖查不到時為 null
    let confidence: Double
    let needsReview: Bool
    let reviewReasons: [String]
    let userConfirmed: Bool?    // 使用者確認/修改過(更正介面)

    var id: String { "\(name)|\(location?.lat ?? 0)|\(location?.lng ?? 0)" }

    var coordinate: CLLocationCoordinate2D? {
        guard let loc = location else { return nil }
        return CLLocationCoordinate2D(latitude: loc.lat, longitude: loc.lng)
    }
}

struct Location: Codable {
    let lat: Double
    let lng: Double
    let formattedAddress: String
    let placeId: String?
}

// MARK: - 分類 → 顏色 / 圖示

let allCategories = ["咖啡廳", "餐廳", "拍照景點", "逛街購物", "戶外自然", "其他"]

extension Place {
    var color: Color {
        switch category {
        case "咖啡廳": return .brown
        case "餐廳": return .red
        case "拍照景點": return .purple
        case "逛街購物": return .blue
        case "戶外自然": return .green
        default: return .gray
        }
    }

    var icon: String {
        switch category {
        case "咖啡廳": return "cup.and.saucer.fill"
        case "餐廳": return "fork.knife"
        case "拍照景點": return "camera.fill"
        case "逛街購物": return "bag.fill"
        case "戶外自然": return "leaf.fill"
        default: return "mappin"
        }
    }
}

// MARK: - JSON 解碼

enum ProcessedPostDecoder {
    /// snake_case(post_id)自動轉成 camelCase(postId)
    static func decode(_ data: Data) throws -> ProcessedPost {
        let decoder = JSONDecoder()
        decoder.keyDecodingStrategy = .convertFromSnakeCase
        return try decoder.decode(ProcessedPost.self, from: data)
    }
}

// MARK: - 地圖畫面

struct SavedPlacesMapView: View {
    let places: [Place]
    @State private var selected: Set<String> = Set(allCategories)

    private var visiblePlaces: [Place] {
        places.filter { selected.contains($0.category) && $0.coordinate != nil }
    }

    var body: some View {
        VStack(spacing: 0) {
            // 分類篩選
            ScrollView(.horizontal, showsIndicators: false) {
                HStack {
                    ForEach(allCategories, id: \.self) { cat in
                        Toggle(cat, isOn: Binding(
                            get: { selected.contains(cat) },
                            set: { isOn in
                                if isOn { selected.insert(cat) } else { selected.remove(cat) }
                            }
                        ))
                        .toggleStyle(.button)
                    }
                }
                .padding(.horizontal)
            }
            .padding(.vertical, 8)

            // 地圖:自動縮放到包含所有標記
            Map(initialPosition: .automatic) {
                ForEach(visiblePlaces) { place in
                    // 需要確認的地點用橘色,提醒使用者
                    Marker(place.name, systemImage: place.icon, coordinate: place.coordinate!)
                        .tint(place.needsReview ? .orange : place.color)
                }
            }
        }
    }
}

// MARK: - 預覽(用 Python 實際輸出的資料)

private let previewJSON = """
{
  "post_id": "sample_002",
  "source_url": "https://www.instagram.com/p/EXAMPLE2/",
  "platform": "instagram",
  "status": "needs_review",
  "places": [
    {
      "name": "象山步道",
      "branch": null,
      "category": "拍照景點",
      "tags": ["夜景", "夕陽"],
      "region": {"city": "台北市", "district": "信義區"},
      "address_hint": "台北市信義區信義路五段150巷",
      "evidence": "#象山步道",
      "location": {
        "lat": 25.032398, "lng": 121.5760939,
        "formatted_address": "象山步道, 信義區, 臺北市",
        "place_id": "osm:way/0", "provider": "nominatim",
        "matched_name": "象山步道顏氏家廟登山口 (日間)", "name_match": 1.0,
        "query": "象山步道 台北市信義區"
      },
      "ai_confidence": 0.55, "confidence": 0.55,
      "needs_review": true, "review_reasons": ["店名的把握度較低"]
    }
  ],
  "extractor": "rules",
  "model": null,
  "processed_at": "2026-11-17T10:29:31+00:00"
}
"""

#Preview {
    let post = try! ProcessedPostDecoder.decode(Data(previewJSON.utf8))
    return SavedPlacesMapView(places: post.places)
}
