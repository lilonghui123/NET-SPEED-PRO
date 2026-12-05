import SwiftUI

/// 与 Windows / Android 统一的深色科技配色
enum NspColors {
    static let bg = Color(hex: 0x060A12)
    static let panel = Color(hex: 0x0C1424)
    static let panel2 = Color(hex: 0x101B2E)
    static let line = Color(hex: 0x1B2A44)
    static let cyan = Color(hex: 0x00E5FF)
    static let blue = Color(hex: 0x2D7BFF)
    static let text = Color(hex: 0xDCE7F5)
    static let dim = Color(hex: 0x7E90AC)
    static let warn = Color(hex: 0xFFB020)
    static let bad = Color(hex: 0xFF5A6E)
    static let good = Color(hex: 0x2BE39B)
}

extension Color {
    init(hex: UInt32) {
        self.init(
            .sRGB,
            red: Double((hex >> 16) & 0xFF) / 255.0,
            green: Double((hex >> 8) & 0xFF) / 255.0,
            blue: Double(hex & 0xFF) / 255.0,
            opacity: 1.0
        )
    }
}

/// 支持动态字体的自定义字号
struct ScaledFont: ViewModifier {
    let size: CGFloat
    let weight: Font.Weight

    func body(content: Content) -> some View {
        content.font(.system(size: UIFontMetrics.default.scaledValue(for: size), weight: weight))
    }
}

extension View {
    func nspFont(_ size: CGFloat, weight: Font.Weight = .regular) -> some View {
        modifier(ScaledFont(size: size, weight: weight))
    }

    func panelStyle() -> some View {
        self
            .padding(14)
            .background(NspColors.panel)
            .clipShape(RoundedRectangle(cornerRadius: 14, style: .continuous))
            .overlay(
                RoundedRectangle(cornerRadius: 14, style: .continuous)
                    .stroke(NspColors.line, lineWidth: 1)
            )
    }
}

struct MetricView: View {
    let label: String
    let value: String
    var unit: String = ""
    var color: Color = NspColors.text

    var body: some View {
        VStack(spacing: 2) {
            Text(label).nspFont(11).foregroundColor(NspColors.dim)
            HStack(alignment: .firstTextBaseline, spacing: 2) {
                Text(value).nspFont(18, weight: .semibold).foregroundColor(color)
                if !unit.isEmpty {
                    Text(unit).nspFont(10).foregroundColor(NspColors.dim)
                }
            }
        }
    }
}