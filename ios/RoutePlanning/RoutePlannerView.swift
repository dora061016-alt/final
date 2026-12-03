import SwiftUI
import MapKit

/// 畫面一：地圖、分類篩選、選地點、設定起終點
struct RoutePlannerView: View {

    @StateObject private var vm = RoutePlannerViewModel()
    @StateObject private var location = LocationManager()
    @State private var cameraPosition: MapCameraPosition = .automatic
    @State private var mapSelection: Int?
    @State private var showResult = false

    var body: some View {
        NavigationStack {
            VStack(spacing: 0) {
                Map(position: $cameraPosition, selection: $mapSelection) {
                    UserAnnotation()
                    ForEach(vm.visiblePlaces.filter(\.selectable)) { place in
                        let selected = vm.selectedPlaceIds.contains(place.id)
                        Marker(place.name, systemImage: selected ? "checkmark" : "mappin",
                               coordinate: place.coordinate!)
                            .tint(Color(hex: place.color).opacity(selected ? 1 : 0.45))
                            .tag(place.id)
                    }
                }
                .frame(height: 280)

                categoryChips

                List {
                    Section("起點與終點") {
                        Picker("起點", selection: $vm.startPlaceId) {
                            Text("目前位置").tag(Int?.none)
                            ForEach(vm.selectablePlaces) { Text($0.name).tag(Int?.some($0.id)) }
                        }
                        Picker("終點", selection: $vm.endChoice) {
                            Text("自動決定（最後一站）").tag(RoutePlannerViewModel.EndChoice.auto)
                            Text("回到起點").tag(RoutePlannerViewModel.EndChoice.returnToStart)
                            ForEach(vm.selectablePlaces) {
                                Text("指定：\($0.name)").tag(RoutePlannerViewModel.EndChoice.place($0.id))
                            }
                        }
                    }
                    Section("選擇地點（已選 \(vm.selectedPlaceIds.count)/\(vm.maxPlaces)）") {
                        if vm.visiblePlaces.isEmpty && !vm.searchText.isEmpty {
                            Text("找不到「\(vm.searchText)」，換個關鍵字，或檢查上面的分類有沒有勾")
                                .font(.subheadline)
                                .foregroundStyle(.secondary)
                        }
                        ForEach(vm.visiblePlaces) { place in
                            placeRow(place)
                                .contentShape(Rectangle())
                                .onTapGesture { vm.toggleSelection(place) }
                        }
                    }
                }
                .refreshable { await vm.load() }   // 下拉重新整理：拿到新分享進來的店家
            }
            .navigationTitle("路線規劃")
            .navigationBarTitleDisplayMode(.inline)
            .searchable(text: $vm.searchText,
                        placement: .navigationBarDrawer(displayMode: .always),
                        prompt: "搜尋店名、地址、貼文內容（例：生魚片、咖啡 大安）")
            .safeAreaInset(edge: .bottom) {
                Button {
                    Task { showResult = await vm.plan(currentLocation: location.coordinate) }
                } label: {
                    Text(vm.isLoading ? "規劃中…" : "規劃路線").frame(maxWidth: .infinity)
                }
                .buttonStyle(.borderedProminent)
                .controlSize(.large)
                .disabled(vm.selectedPlaceIds.isEmpty || vm.isLoading)
                .padding()
                .background(.bar)
            }
            .navigationDestination(isPresented: $showResult) { RouteResultView(vm: vm) }
            .alert("提醒", isPresented: Binding(get: { vm.alertMessage != nil },
                                               set: { if !$0 { vm.alertMessage = nil } })) {
                Button("好") {}
            } message: {
                Text(vm.alertMessage ?? "")
            }
            .task { await vm.load() }
            // 打字停 0.3 秒才搜尋；再打字時，上一次的搜尋會自動取消
            .task(id: vm.searchText) {
                try? await Task.sleep(for: .milliseconds(300))
                guard !Task.isCancelled else { return }
                await vm.search()
            }
            .onAppear { location.requestLocation() }
            .onChange(of: mapSelection) { _, id in
                guard let id, let place = vm.places.first(where: { $0.id == id }) else { return }
                vm.toggleSelection(place)
                mapSelection = nil
            }
        }
    }

    private var categoryChips: some View {
        ScrollView(.horizontal, showsIndicators: false) {
            HStack(spacing: 8) {
                ForEach(vm.categories) { category in
                    let isOn = vm.visibleCategoryIds.contains(category.id)
                    Button { vm.toggleCategory(category) } label: {
                        Label(category.name, systemImage: "circle.fill")
                            .font(.subheadline)
                            .padding(.horizontal, 12).padding(.vertical, 6)
                            .background(isOn ? Color(hex: category.color).opacity(0.18) : Color(.systemGray6),
                                        in: Capsule())
                    }
                    .tint(isOn ? Color(hex: category.color) : .secondary)
                }
            }
            .padding(.horizontal).padding(.vertical, 8)
        }
    }

    private func placeRow(_ place: Place) -> some View {
        let selected = vm.selectedPlaceIds.contains(place.id)
        return HStack(spacing: 12) {
            Circle().fill(Color(hex: place.color)).frame(width: 12, height: 12)
            VStack(alignment: .leading, spacing: 2) {
                Text(place.name)
                if let address = place.address { Text(address).font(.caption).foregroundStyle(.secondary) }
                if let hours = place.openingHours, !hours.isEmpty {
                    Label("\(hours)（依貼文）", systemImage: "clock")
                        .font(.caption).foregroundStyle(.secondary).lineLimit(2)
                }
                if let reason = vm.matchReason(for: place) {
                    Text(reason).font(.caption2).foregroundStyle(.blue).lineLimit(2)
                }
                if let note = place.note { Text(note).font(.caption).foregroundStyle(.orange) }
            }
            Spacer()
            Image(systemName: selected ? "checkmark.circle.fill" : "circle")
                .foregroundStyle(selected ? Color(hex: place.color) : .secondary)
        }
        .opacity(place.selectable ? 1 : 0.5)
    }
}
