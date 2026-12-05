import SwiftUI

/// 线程管理中心：目标/活跃线程、进度、每线程实时速率
struct ThreadsView: View {
    @EnvironmentObject var engine: SpeedEngine
    private var st: SpeedUiState { engine.state }

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            VStack(alignment: .leading, spacing: 2) {
                Text("线程管理中心").nspFont(16, weight: .bold).foregroundColor(NspColors.text)
                Text("实时监控每个连接的传输速率与分配区段").nspFont(10).foregroundColor(NspColors.dim)
            }
            .padding(.top, 10)

            HStack(spacing: 8) {
                statCard("目标线程", "\(st.threads)", NspColors.cyan)
                statCard("活跃线程", "\(st.activeThreads)", NspColors.good)
                statCard("进度", "\(Int(st.progress * 100))", NspColors.text)
            }

            Text(st.running
                 ? "阶段：\(st.phase)   已传输 \(Units.fmtBytes(st.bytes))"
                 : "当前无进行中的测速任务")
                .nspFont(10).foregroundColor(NspColors.dim)

            if st.threadStats.isEmpty {
                VStack {
                    Spacer()
                    Text("开始测速后显示各线程实时速率").nspFont(11).foregroundColor(NspColors.dim)
                    Spacer()
                }
                .frame(maxWidth: .infinity)
                .frame(height: 220)
                .background(NspColors.panel)
                .clipShape(RoundedRectangle(cornerRadius: 14))
                Spacer()
            } else {
                let maxBps = max(st.threadStats.map { $0.bps }.max() ?? 1, 1)
                ScrollView {
                    LazyVStack(spacing: 6) {
                        ForEach(st.threadStats) { t in
                            HStack(spacing: 8) {
                                Text("#" + String(format: "%02d", t.id))
                                    .nspFont(11).foregroundColor(NspColors.dim)
                                    .frame(width: 38, alignment: .leading)

                                GeometryReader { geo in
                                    ZStack(alignment: .leading) {
                                        Capsule().fill(NspColors.panel2)
                                        Capsule()
                                            .fill(t.state == 2 ? NspColors.warn : NspColors.cyan)
                                            .frame(width: geo.size.width * CGFloat(min(max(t.bps / maxBps, 0), 1)))
                                    }
                                }
                                .frame(height: 6)

                                Text(Units.fmtSpeed(t.bps, st.unit))
                                    .nspFont(11).foregroundColor(NspColors.text)
                                    .frame(width: 62, alignment: .trailing)
                                Text(Units.fmtBytes(t.bytes))
                                    .nspFont(9).foregroundColor(NspColors.dim)
                                    .frame(width: 66, alignment: .trailing)
                            }
                            .padding(.horizontal, 12)
                            .padding(.vertical, 9)
                            .background(NspColors.panel)
                            .clipShape(RoundedRectangle(cornerRadius: 10))
                        }
                    }
                }
            }
        }
        .padding(.horizontal, 16)
        .background(NspColors.bg.ignoresSafeArea())
    }

    private func statCard(_ label: String, _ value: String, _ color: Color) -> some View {
        VStack(spacing: 3) {
            Text(label).nspFont(10).foregroundColor(NspColors.dim)
            Text(value).nspFont(18, weight: .semibold).foregroundColor(color)
        }
        .frame(maxWidth: .infinity)
        .panelStyle()
    }
}