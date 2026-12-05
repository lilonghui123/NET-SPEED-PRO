import SwiftUI

/// 设置页：测速参数（与 Windows / Android 同字段）、单位、自动线程、关于
struct SettingsView: View {
    @EnvironmentObject var engine: SpeedEngine
    @Binding var config: TestConfig
    var onSave: (TestConfig) -> Void

    @State private var url = ""
    @State private var dlUrl = ""
    @State private var ulUrl = ""
    @State private var threads = "8"
    @State private var duration = "10"
    @State private var cap = "200"
    @State private var auto = true
    @State private var unit = Units.mbps
    @State private var savedTip = false

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 12) {
                VStack(alignment: .leading, spacing: 2) {
                    Text("设置").nspFont(16, weight: .bold).foregroundColor(NspColors.text)
                    Text("参数与 Windows 版一致，测速结果采用相同单位与计算标准")
                        .nspFont(10).foregroundColor(NspColors.dim)
                }
                .padding(.top, 10)

                field("测速地址（自动跟随 302 重定向）", text: $url)
                field("自定义下载地址（留空使用上面的地址）", text: $dlUrl)
                field("上传接口", text: $ulUrl)

                HStack(spacing: 10) {
                    numberField("线程数 1-64", text: $threads)
                    numberField("单阶段时长(秒)", text: $duration)
                    numberField("下载上限(MB)", text: $cap)
                }

                HStack {
                    VStack(alignment: .leading, spacing: 2) {
                        Text("自动线程优化").nspFont(12).foregroundColor(NspColors.text)
                        Text("按握手延迟自动选择 4/8/16 线程").nspFont(9).foregroundColor(NspColors.dim)
                    }
                    Spacer()
                    Toggle("", isOn: $auto)
                        .labelsHidden()
                        .tint(NspColors.cyan)
                }

                Text("显示单位").nspFont(10).foregroundColor(NspColors.dim)
                HStack(spacing: 8) {
                    ForEach([Units.mbps, Units.mbPerSec, Units.kbPerSec], id: \.self) { u in
                        Button {
                            unit = u
                        } label: {
                            Text(u)
                                .nspFont(11)
                                .foregroundColor(unit == u ? NspColors.cyan : NspColors.dim)
                                .padding(.horizontal, 14)
                                .padding(.vertical, 8)
                                .background(unit == u ? NspColors.cyan.opacity(0.18) : NspColors.panel2)
                                .clipShape(RoundedRectangle(cornerRadius: 8))
                        }
                        .buttonStyle(.plain)
                    }
                }

                Button {
                    save()
                } label: {
                    Text(savedTip ? "已保存" : "保存设置")
                        .nspFont(14, weight: .bold)
                        .foregroundColor(Color(hex: 0x04121C))
                        .frame(maxWidth: .infinity)
                        .frame(height: 46)
                        .background(NspColors.cyan)
                        .clipShape(RoundedRectangle(cornerRadius: 10))
                }
                .buttonStyle(.plain)
                .padding(.top, 4)

                VStack(alignment: .leading, spacing: 4) {
                    Text("关于").nspFont(12, weight: .semibold).foregroundColor(NspColors.text)
                    Text("NET SPEED PRO 1.0 · iOS").nspFont(10).foregroundColor(NspColors.dim)
                    Text("多线程真实网络测速（下载/上传/延迟/抖动/丢包），测速算法与 Windows、Android 版统一。")
                        .nspFont(10).foregroundColor(NspColors.dim)
                    Text("数据全部来自真实网络传输，不含任何模拟数据。")
                        .nspFont(10).foregroundColor(NspColors.good)
                    Text("iOS 后台运行受系统限制：切到后台会暂停测速，回到前台可继续。")
                        .nspFont(9).foregroundColor(NspColors.dim)
                }
                .panelStyle()
                .padding(.top, 4)
            }
            .padding(.horizontal, 16)
            .padding(.bottom, 24)
        }
        .background(NspColors.bg.ignoresSafeArea())
        .onAppear { loadFromConfig() }
    }

    private func field(_ label: String, text: Binding<String>) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(label).nspFont(10).foregroundColor(NspColors.dim)
            TextField("", text: text)
                .nspFont(13)
                .foregroundColor(NspColors.text)
                .padding(10)
                .background(NspColors.panel)
                .clipShape(RoundedRectangle(cornerRadius: 10))
                .overlay(RoundedRectangle(cornerRadius: 10).stroke(NspColors.line, lineWidth: 1))
                .autocorrectionDisabled(true)
                .textInputAutocapitalization(.never)
                .keyboardType(.URL)
        }
    }

    private func numberField(_ label: String, text: Binding<String>) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(label).nspFont(10).foregroundColor(NspColors.dim)
            TextField("", text: text)
                .nspFont(13)
                .foregroundColor(NspColors.text)
                .keyboardType(.numberPad)
                .padding(10)
                .background(NspColors.panel)
                .clipShape(RoundedRectangle(cornerRadius: 10))
                .overlay(RoundedRectangle(cornerRadius: 10).stroke(NspColors.line, lineWidth: 1))
        }
    }

    private func loadFromConfig() {
        url = config.url
        dlUrl = config.downloadUrl
        ulUrl = config.uploadUrl
        threads = "\(config.threads)"
        duration = "\(config.durationSec)"
        cap = "\(config.capMb)"
        auto = config.autoThreads
        unit = config.unit
    }

    private func save() {
        var c = config
        c.url = url.trimmingCharacters(in: .whitespacesAndNewlines)
        c.downloadUrl = dlUrl.trimmingCharacters(in: .whitespacesAndNewlines)
        c.uploadUrl = ulUrl.trimmingCharacters(in: .whitespacesAndNewlines)
        c.threads = min(max(Int(threads) ?? 8, 1), 64)
        c.durationSec = min(max(Int(duration) ?? 10, 3), 60)
        c.capMb = min(max(Int(cap) ?? 200, 20), 2048)
        c.autoThreads = auto
        c.unit = unit
        config = c
        engine.setUnit(c.unit)
        engine.setThreads(c.threads)
        onSave(c)
        savedTip = true
        DispatchQueue.main.asyncAfter(deadline: .now() + 1.5) { savedTip = false }
    }
}