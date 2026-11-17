import SwiftUI
import MapKit

/// 畫面二：顯示後端排好的路線、拖曳調整、開啟 Google Maps
struct RouteResultView: View {

    @ObservedObject var vm: RoutePlannerViewModel
    @Environment(\.openURL) private var openURL
    @State private var cameraPosition: MapCameraPosition = .automatic

    var body: some View {
        if let route = vm.route {
            VStack(spacing: 0) {
                Map(position: $cameraPosition) {
                    MapPolyline(coordinates: route.points.map(\.coordinate)).stroke(.blue, lineWidth: 4)
                    ForEach(route.points.filter(\.showOnMap)) { point in
                        Marker(point.name, monogram: Text(point.label), coordinate: point.coordinate)
                            .tint(Color(hex: point.color))
                    }
                }
                .frame(height: 300)

                List {
                    Section {
                        LabeledContent("總直線距離", value: route.totalDistanceText)
                        LabeledContent("停留站數", value: "\(route.stopCount) 站")
                        Button("回復成最短順序") { vm.resetToOptimalOrder() }
                        ForEach(route.notes, id: \.self) { Text($0).font(.footnote).foregroundStyle(.secondary) }
                    } footer: {
                        Text("距離為直線距離，實際路程請以 Google Maps 為準。")
                    }

                    Section("路線順序（按右上角「編輯」可拖曳調整）") {
                        if let start = route.start { pointRow(start) }
                        ForEach(route.stops) { pointRow($0) }
                            .onMove(perform: vm.moveStops)
                        if let end = route.end { pointRow(end) }
                    }

                    Section {
                        ForEach(route.googleMapsLinks, id: \.self) { link in
                            Button(link.title, systemImage: "arrow.triangle.turn.up.right.diamond.fill") {
                                if let url = URL(string: link.url) { openURL(url) }
                            }
                        }
                    } footer: {
                        Text("交通方式可在 Google Maps 裡切換。搭大眾運輸時多站路線可能不支援，請改用每一站的「導航」按鈕。")
                    }
                }
            }
            .navigationTitle("建議路線")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar { EditButton() }
        } else {
            ContentUnavailableView("尚未規劃路線", systemImage: "map")
        }
    }

    private func pointRow(_ point: RoutePoint) -> some View {
        HStack(spacing: 12) {
            Text(point.label)
                .font(.subheadline.bold())
                .frame(width: 30, height: 30)
                .background(Color(hex: point.color).opacity(0.2), in: Circle())
            VStack(alignment: .leading, spacing: 2) {
                Text(point.name)
                if let text = point.distanceText { Text(text).font(.caption).foregroundStyle(.secondary) }
            }
            Spacer()
            if let link = point.navigationUrl, let url = URL(string: link) {
                Button("導航") { openURL(url) }.buttonStyle(.bordered).font(.caption)
            }
        }
    }
}
