import SwiftUI

/// 测速历史：本地 SQLite 记录，支持导出 CSV 与分享 HTML 报告
struct HistoryView: View {
    @EnvironmentObject var engine: SpeedEngine
    @State private var rows: [TestResult] = []
    @State private var csvURL: URL?
    @State private var reportURL: URL?
    @State private var showClearAlert = false

    private var unit: String { engine.state.unit }

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack {
                VStack(alignment: .leading, spacing: 2) {
                    Text("测速历史").nspFont(16, weight: .bold).foregroundColor(NspColors.text)
                    Text("共 \(rows.count) 条记录，本地 SQLite 存储").nspFont(10).foregroundColor(NspColors.dim)
                }
                Spacer()
                if let url = csvURL {
                    ShareLink(item: url) {
                        Text("导出 CSV").nspFont(11).foregroundColor(NspColors.cyan)
                    }
                }
                if let url = reportURL {
                    ShareLink(item: url) {
                        Text("分享报告").nspFont(11).foregroundColor(NspColors.cyan)
                    }
                }
                Button {
                    showClearAlert = true
                } label: {
                    Text("清空").nspFont(11).foregroundColor(NspColors.bad)
                }
                .buttonStyle(.plain)
            }
            .padding(.top, 10)

            if rows.isEmpty {
                VStack {
                    Spacer()
                    Text("暂无历史记录").nspFont(11).foregroundColor(NspColors.dim)
                    Spacer()
                }
                .frame(maxWidth: .infinity)
                .frame(height: 220)
                .background(NspColors.panel)
                .clipShape(RoundedRectangle(cornerRadius: 14))
                Spacer()
            } else {
                ScrollView {
                    LazyVStack(spacing: 8) {
                        ForEach(rows) { r in
                            VStack(alignment: .leading, spacing: 6) {
                                HStack {
                                    Text(r.time).nspFont(11).foregroundColor(NspColors.text)
                                    Spacer()
                                    Text("\(r.threads) 线程 · \(String(format: "%.1f", r.duration))s")
                                        .nspFont(9).foregroundColor(NspColors.dim)
                                }
                                HStack {
                                    Spacer()
                                    MetricView(label: "下载", value: Units.fmtSpeed(r.dlAvg, unit), unit: unit, color: NspColors.cyan)
                                    Spacer()
                                    MetricView(label: "上传", value: Units.fmtSpeed(r.ulAvg, unit), unit: unit, color: NspColors.blue)
                                    Spacer()
                                    MetricView(label: "Ping", value: String(format: "%.0f", r.ping), unit: "ms")
                                    Spacer()
                                    MetricView(label: "抖动", value: String(format: "%.1f", r.jitter), unit: "ms")
                                    Spacer()
                                    MetricView(label: "丢包", value: String(format: "%.1f", r.loss), unit: "%")
                                    Spacer()
                                }
                                Text("\(r.netType) · \(Units.fmtBytes(r.bytesDl))")
                                    .nspFont(9).foregroundColor(NspColors.dim)
                            }
                            .panelStyle()
                        }
                    }
                }
            }
        }
        .padding(.horizontal, 16)
        .background(NspColors.bg.ignoresSafeArea())
        .onAppear { reload() }
        .onChange(of: engine.state.running) { _ in reload() }
        .alert("确认清空全部历史记录？", isPresented: $showClearAlert) {
            Button("清空", role: .destructive) {
                HistoryStore.shared.clear()
                reload()
            }
            Button("取消", role: .cancel) {}
        }
    }

    private func reload() {
        rows = HistoryStore.shared.list()
        let csv = HistoryStore.shared.csv(rows)
        let f = FileManager.default.temporaryDirectory
            .appendingPathComponent("NET_SPEED_PRO_History.csv")
        try? csv.write(to: f, atomically: true, encoding: .utf8)
        csvURL = rows.isEmpty ? nil : f

        let html = HistoryStore.shared.htmlReport(rows)
        let h = FileManager.default.temporaryDirectory
            .appendingPathComponent("NET_SPEED_PRO_Report.html")
        try? html.write(to: h, atomically: true, encoding: .utf8)
        reportURL = rows.isEmpty ? nil : h
    }
}