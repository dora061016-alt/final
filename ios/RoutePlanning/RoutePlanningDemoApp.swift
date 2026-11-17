import SwiftUI

/// 單獨測試路線規劃用的 App 入口。
/// ⚠️ 併進組員的主專案時請刪掉這個檔案（一個 App 只能有一個 @main），
/// 改成在主專案裡放 RoutePlannerView()。
@main
struct RoutePlanningDemoApp: App {
    var body: some Scene {
        WindowGroup {
            RoutePlannerView()
        }
    }
}
