import SwiftUI

/// 主容器：底部 Tab（测速 / 线程 / 历史 / 设置），iPhone 与 iPad 通用
struct RootView: View {
    @StateObject private var engine = SpeedEngine.shared
    @State private var config = SettingsStore.load()
    @State private var tab = 0

    var body: some View {
        TabView(selection: $tab) {
            DashboardView(config: $config,
                          onThreadChange: { n in
                              engine.setThreads(n)
                              config.threads = n
                              config.autoThreads = false
                              SettingsStore.save(config)
                          },
                          onUnitChange: { u in
                              engine.setUnit(u)
                              config.unit = u
                              SettingsStore.save(config)
                          })
                .tabItem { Label("测速", systemImage: "speedometer") }
                .tag(0)

            ThreadsView()
                .tabItem { Label("线程", systemImage: "list.bullet") }
                .tag(1)

            HistoryView()
                .tabItem { Label("历史", systemImage: "clock.arrow.circlepath") }
                .tag(2)

            SettingsView(config: $config) { saved in
                SettingsStore.save(saved)
            }
            .tabItem { Label("设置", systemImage: "gearshape") }
            .tag(3)
        }
        .environmentObject(engine)
        .accentColor(NspColors.cyan)
        .preferredColorScheme(.dark)
        .onAppear {
            engine.setUnit(config.unit)
            engine.setThreads(config.threads)
            engine.refreshNetInfo()
        }
        .onChange(of: scenePhase) { phase in
            // 遵循 iOS 后台规则：进入后台自动暂停，回到前台可继续
            if phase == .background && engine.state.running && !engine.state.paused {
                engine.pause()
            }
        }
    }

    @Environment(\.scenePhase) private var scenePhase
}

@main
struct NetSpeedProApp: App {
    var body: some Scene {
        WindowGroup {
            RootView()
                .background(NspColors.bg.ignoresSafeArea())
        }
    }
}