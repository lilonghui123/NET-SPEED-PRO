import SwiftUI

/// 测速主页：大仪表盘 + 关键指标 + 线程选择 + 开始/暂停/停止 + 结果卡片
struct DashboardView: View {
    @EnvironmentObject var engine: SpeedEngine
    @Binding var config: TestConfig
    var onThreadChange: (Int) -> Void
    var onUnitChange: (String) -> Void

    private var st: SpeedUiState { engine.state }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 10) {
                header
                unitSwitch

                let showingUp = st.phase == "上传测速"
                let liveValue = showingUp ? st.upBps : st.downBps
                let displayValue = st.running ? liveValue : (showingUp ? (st.result?.ulAvg ?? 0) : (st.result?.dlAvg ?? 0))

                GaugeView(
                    valueBps: displayValue,
                    unit: st.unit,
                    label: showingUp ? "UPLOAD" : "DOWNLOAD",
                    subLabel: st.phase,
                    subValue: st.running ? "\(Int(st.progress * 100))%" : "",
                    active: st.running || st.result != nil
                )
                .frame(height: 280)
                .frame(maxWidth: .infinity)

                HStack {
                    Spacer()
                    MetricView(label: "PING", value: st.ping > 0 ? String(format: "%.0f", st.ping) : "--",
                               unit: "ms", color: NspColors.cyan)
                    Spacer()
                    MetricView(label: "JITTER", value: st.jitter > 0 ? String(format: "%.1f", st.jitter) : "--",
                               unit: "ms")
                    Spacer()
                    MetricView(label: "丢包", value: String(format: "%.1f", st.loss), unit: "%",
                               color: st.loss > 1 ? NspColors.bad : NspColors.good)
                    Spacer()
                }

                HStack(spacing: 10) {
                    downloadCard
                    uploadCard
                }

                Text("线程数 THREADS").nspFont(10).foregroundColor(NspColors.dim)
                threadChips

                actionButtons

                Text(st.message.isEmpty ? "点击开始测速，将进行真实的多线程下载/上传测试" : st.message)
                    .nspFont(10)
                    .foregroundColor(NspColors.dim)
                    .frame(maxWidth: .infinity, alignment: .center)
                    .multilineTextAlignment(.center)

                if let r = st.result {
                    ResultCardView(result: r, unit: st.unit, reportURL: st.reportURL)
                }
            }
            .padding(.horizontal, 16)
            .padding(.bottom, 24)
        }
        .background(NspColors.bg.ignoresSafeArea())
        .onAppear { engine.refreshNetInfo() }
    }

    private var header: some View {
        HStack(alignment: .center) {
            VStack(alignment: .leading, spacing: 2) {
                Text("NET SPEED PRO").nspFont(17, weight: .bold).foregroundColor(NspColors.text)
                Text("真实多线程网络测速 · iOS").nspFont(10).foregroundColor(NspColors.dim)
            }
            Spacer()
            Text(st.netType.isEmpty ? "网络检测中" : st.netType)
                .nspFont(10)
                .foregroundColor(netColor)
                .padding(.horizontal, 10)
                .padding(.vertical, 5)
                .background(netColor.opacity(0.14))
                .clipShape(Capsule())
        }
        .padding(.top, 8)
    }

    private var netColor: Color {
        if st.netType.contains("Wi") { return NspColors.good }
        if st.netType.contains("蜂窝") || st.netType.contains("5G") { return NspColors.cyan }
        return NspColors.warn
    }

    private var unitSwitch: some View {
        HStack(spacing: 6) {
            ForEach([Units.mbps, Units.mbPerSec, Units.kbPerSec], id: \.self) { u in
                Button {
                    onUnitChange(u)
                } label: {
                    Text(u)
                        .nspFont(11)
                        .foregroundColor(st.unit == u ? NspColors.cyan : NspColors.dim)
                        .padding(.horizontal, 12)
                        .padding(.vertical, 5)
                        .background(st.unit == u ? NspColors.blue.opacity(0.22) : NspColors.panel2)
                        .clipShape(RoundedRectangle(cornerRadius: 6))
                }
                .buttonStyle(.plain)
            }
        }
    }

    private var downloadCard: some View {
        VStack(alignment: .leading, spacing: 4) {
            Text("下载 DOWNLOAD").nspFont(10).foregroundColor(NspColors.dim)
            HStack(alignment: .firstTextBaseline, spacing: 3) {
                Text(Units.fmtSpeed(st.running ? st.avgDown : (st.result?.dlAvg ?? 0), st.unit))
                    .nspFont(20, weight: .bold).foregroundColor(NspColors.cyan)
                Text(st.unit).nspFont(10).foregroundColor(NspColors.dim)
            }
            SparklineView(samples: st.downSamples, color: NspColors.cyan).frame(height: 34)
            Text("峰值 \(Units.fmtSpeed(st.maxDown, st.unit)) · \(Units.fmtBytes(st.bytes))")
                .nspFont(9).foregroundColor(NspColors.dim)
        }
        .panelStyle()
    }

    private var uploadCard: some View {
        VStack(alignment: .leading, spacing: 4) {
            Text("上传 UPLOAD").nspFont(10).foregroundColor(NspColors.dim)
            HStack(alignment: .firstTextBaseline, spacing: 3) {
                Text(Units.fmtSpeed(st.running ? st.avgUp : (st.result?.ulAvg ?? 0), st.unit))
                    .nspFont(20, weight: .bold).foregroundColor(NspColors.blue)
                Text(st.unit).nspFont(10).foregroundColor(NspColors.dim)
            }
            SparklineView(samples: st.upSamples, color: NspColors.blue).frame(height: 34)
            Text("峰值 \(Units.fmtSpeed(st.maxUp, st.unit)) · " +
                 (st.running ? "活跃 \(st.activeThreads) 线程" : "\(st.threads) 线程"))
                .nspFont(9).foregroundColor(NspColors.dim)
        }
        .panelStyle()
    }

    private var threadChips: some View {
        HStack(spacing: 6) {
            ForEach([1, 2, 4, 8, 16, 32, 64], id: \.self) { n in
                Button {
                    onThreadChange(n)
                } label: {
                    Text("\(n)")
                        .nspFont(12)
                        .foregroundColor(st.threads == n ? NspColors.cyan : NspColors.dim)
                        .frame(maxWidth: .infinity)
                        .frame(height: 30)
                        .background(st.threads == n ? NspColors.cyan.opacity(0.16) : NspColors.panel2)
                        .clipShape(RoundedRectangle(cornerRadius: 8))
                }
                .buttonStyle(.plain)
                .disabled(st.running)
            }
        }
    }

    private var actionButtons: some View {
        HStack(spacing: 10) {
            Button {
                if !st.running {
                    engine.start(config: config)
                } else if st.paused {
                    engine.resume()
                } else {
                    engine.pause()
                }
            } label: {
                Text(!st.running ? "开始测速" : (st.paused ? "继续" : "暂停"))
                    .nspFont(15, weight: .bold)
                    .foregroundColor(Color(hex: 0x04121C))
                    .frame(maxWidth: .infinity)
                    .frame(height: 50)
                    .background(st.running && !st.paused ? NspColors.warn : NspColors.cyan)
                    .clipShape(RoundedRectangle(cornerRadius: 12))
            }
            .buttonStyle(.plain)

            Button {
                engine.stop()
            } label: {
                Text("停止")
                    .nspFont(14)
                    .foregroundColor(st.running ? NspColors.text : NspColors.dim)
                    .frame(width: 92, height: 50)
                    .background(NspColors.panel2)
                    .clipShape(RoundedRectangle(cornerRadius: 12))
                    .overlay(RoundedRectangle(cornerRadius: 12).stroke(NspColors.line, lineWidth: 1))
            }
            .buttonStyle(.plain)
            .disabled(!st.running)
        }
    }
}

struct ResultCardView: View {
    let result: TestResult
    let unit: String
    var reportURL: URL?

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Text(result.cancelled ? "本次测速已中止" : "测速结果")
                    .nspFont(13, weight: .semibold).foregroundColor(NspColors.text)
                Spacer()
                Text(result.time).nspFont(9).foregroundColor(NspColors.dim)
            }
            HStack {
                Spacer()
                MetricView(label: "下载均值", value: Units.fmtSpeed(result.dlAvg, unit), unit: unit, color: NspColors.cyan)
                Spacer()
                MetricView(label: "下载峰值", value: Units.fmtSpeed(result.dlMax, unit), unit: unit, color: NspColors.cyan)
                Spacer()
                MetricView(label: "上传均值", value: Units.fmtSpeed(result.ulAvg, unit), unit: unit, color: NspColors.blue)
                Spacer()
                MetricView(label: "上传峰值", value: Units.fmtSpeed(result.ulMax, unit), unit: unit, color: NspColors.blue)
                Spacer()
            }
            HStack {
                Spacer()
                MetricView(label: "Ping", value: String(format: "%.0f", result.ping), unit: "ms")
                Spacer()
                MetricView(label: "Jitter", value: String(format: "%.1f", result.jitter), unit: "ms")
                Spacer()
                MetricView(label: "丢包", value: String(format: "%.1f", result.loss), unit: "%")
                Spacer()
                MetricView(label: "线程", value: "\(result.threads)")
                Spacer()
                MetricView(label: "耗时", value: String(format: "%.1f", result.duration), unit: "s")
                Spacer()
            }
            Text("下载量 \(Units.fmtBytes(result.bytesDl)) · 上传量 \(Units.fmtBytes(result.bytesUl)) · \(result.netType)")
                .nspFont(9).foregroundColor(NspColors.dim)
            Text("服务器 \(result.server)")
                .nspFont(9).foregroundColor(NspColors.dim).lineLimit(1)

            if let url = reportURL {
                ShareLink(item: url) {
                    Text("分享测速报告")
                        .nspFont(12, weight: .semibold)
                        .foregroundColor(NspColors.cyan)
                }
            }
        }
        .panelStyle()
    }
}