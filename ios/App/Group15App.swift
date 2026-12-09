// Group15App.swift — App 的入口：把各組員的畫面組合成一個 App
//
// 下方分頁：
//   地圖與路線（趙悅廷：ios/RoutePlanning/）
//   待確認    （趙孔瑞屏：ios/Correction/）
// 之後的畫面（收藏清單…）做好再加一個 .tabItem 就好。
// 分享選單（Share Extension）是另一個 target，不在這裡：見 ios/ShareExtension/README.md
//
// ⚠️ 一個 App 只能有一個 @main：加入 Xcode 專案時，
//    不要加 ios/RoutePlanning/RoutePlanningDemoApp.swift（那是單獨測試路線規劃用的）

import SwiftUI

@main
struct Group15App: App {
    var body: some Scene {
        WindowGroup {
            TabView {
                RoutePlannerView()
                    .tabItem { Label("地圖與路線", systemImage: "map") }

                NeedsInputListView()
                    .tabItem { Label("待確認", systemImage: "exclamationmark.bubble") }
            }
        }
    }
}
