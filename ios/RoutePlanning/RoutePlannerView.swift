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
                        ForEach(vm.visiblePlaces) { place in
                            placeRow(place)
                                .contentShape(Rectangle())
                                .onTapGesture { vm.toggleSelection(place) }
                        }
                    }
                }
            }
            .navigationTitle("路線規劃")
            .navigationBarTitleDisplayMode(.inline)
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
                chip("全部", color: .primary, isOn: vm.selectedCategoryId == nil) {
                    vm.selectCategory(nil)
                }
                ForEach(vm.categories) { category in
                    chip(category.name, color: Color(hex: category.color),
                         isOn: vm.selectedCategoryId == category.id) {
                        vm.selectCategory(category.id)
                    }
                }
            }
            .padding(.horizontal).padding(.vertical, 8)
        }
    }

    /// 分類按鈕：圓點永遠是分類的顏色；被選到的那顆底色加深
    private func chip(_ title: String, color: Color, isOn: Bool, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            HStack(spacing: 6) {
                Circle().fill(color).frame(width: 10, height: 10)
                Text(title).foregroundStyle(isOn ? color : .primary)
            }
            .font(.subheadline.weight(isOn ? .semibold : .regular))
            .padding(.horizontal, 12).padding(.vertical, 6)
            .background(isOn ? color.opacity(0.18) : Color(.systemGray6), in: Capsule())
            .overlay(Capsule().stroke(isOn ? color : .clear, lineWidth: 1.5))
        }
        .buttonStyle(.plain)
    }

    private func placeRow(_ place: Place) -> some View {
        let selected = vm.selectedPlaceIds.contains(place.id)
        return HStack(spacing: 12) {
            Circle().fill(Color(hex: place.color)).frame(width: 12, height: 12)
            VStack(alignment: .leading, spacing: 2) {
                Text(place.name)
                if let address = place.address { Text(address).font(.caption).foregroundStyle(.secondary) }
                if let note = place.note { Text(note).font(.caption).foregroundStyle(.orange) }
            }
            Spacer()
            Image(systemName: selected ? "checkmark.circle.fill" : "circle")
                .foregroundStyle(selected ? Color(hex: place.color) : .secondary)
        }
        .opacity(place.selectable ? 1 : 0.5)
    }
}
