import SwiftUI
import UIKit

/// 大型圆形测速仪表盘（240° 弧 + 渐变进度 + 中央数值），与 Windows/Android 视觉一致
struct GaugeView: View {
    var valueBps: Double
    var unit: String
    var label: String
    var subLabel: String
    var subValue: String
    var active: Bool

    private var displayValue: Double {
        Units.fromBps(active ? valueBps : 0, unit: unit)
    }

    private var scale: Double {
        let v = displayValue
        let base: Double
        switch v {
        case ..<10: base = 10
        case ..<25: base = 25
        case ..<50: base = 50
        case ..<100: base = 100
        case ..<250: base = 250
        case ..<500: base = 500
        case ..<1000: base = 1000
        default: base = 2000
        }
        var s = base
        while s < v { s *= 2 }
        return s
    }

    var body: some View {
        GeometryReader { geo in
            let w = geo.size.width
            let h = geo.size.height
            let cx = w / 2
            let cy = h / 2
            let radius = min(w, h) / 2 * 0.86
            let stroke = radius * 0.12
            let ratio = min(max(displayValue / scale, 0), 1)

            ZStack {
                // 轨道
                GaugeArc(startAngle: 150, sweep: 240)
                    .stroke(Color(hex: 0x16233A), style: StrokeStyle(lineWidth: stroke, lineCap: .round))
                    .frame(width: radius * 2, height: radius * 2)
                    .position(x: cx, y: cy)

                // 进度弧
                GaugeArc(startAngle: 150, sweep: 240 * ratio)
                    .stroke(
                        AngularGradient(
                            gradient: Gradient(colors: [NspColors.blue, NspColors.cyan, Color(hex: 0x6FF7FF), NspColors.blue]),
                            center: .center,
                            startAngle: .degrees(150),
                            endAngle: .degrees(390)
                        ),
                        style: StrokeStyle(lineWidth: stroke, lineCap: .round)
                    )
                    .frame(width: radius * 2, height: radius * 2)
                    .position(x: cx, y: cy)

                // 弧端光点
                if ratio > 0.002 {
                    let angle = (150 + 240 * ratio) * .pi / 180
                    Circle()
                        .fill(NspColors.cyan)
                        .frame(width: stroke * 0.84, height: stroke * 0.84)
                        .position(x: cx + CGFloat(cos(angle)) * radius,
                                  y: cy + CGFloat(sin(angle)) * radius)
                        .shadow(color: NspColors.cyan.opacity(0.7), radius: 8)
                }

                // 刻度
                ForEach(0...20, id: \.self) { i in
                    let angle = (150 + 240 * Double(i) / 20) * .pi / 180
                    let r1 = radius + stroke * 0.75
                    let r2 = radius + stroke * (i % 5 == 0 ? 1.05 : 0.92)
                    Path { p in
                        p.move(to: CGPoint(x: cx + CGFloat(cos(angle)) * r1, y: cy + CGFloat(sin(angle)) * r1))
                        p.addLine(to: CGPoint(x: cx + CGFloat(cos(angle)) * r2, y: cy + CGFloat(sin(angle)) * r2))
                    }
                    .stroke(NspColors.dim.opacity(0.35), lineWidth: 2)
                }

                // 文字
                VStack(spacing: 2) {
                    Text(label).nspFont(radius * 0.14).foregroundColor(NspColors.dim)
                    Text(valueText).nspFont(radius * 0.58, weight: .bold).foregroundColor(NspColors.cyan)
                    Text(unit).nspFont(radius * 0.15).foregroundColor(NspColors.dim)
                    HStack(spacing: 4) {
                        Text(subLabel).nspFont(radius * 0.13).foregroundColor(NspColors.text.opacity(0.8))
                        if !subValue.isEmpty {
                            Text(subValue).nspFont(radius * 0.13, weight: .semibold)
                                .foregroundColor(NspColors.cyan)
                        }
                    }
                }
                .position(x: cx, y: cy)

                // 起止刻度值
                Text("0").nspFont(radius * 0.12).foregroundColor(NspColors.dim)
                    .position(x: cx + CGFloat(cos(150 * .pi / 180)) * (radius - stroke * 1.4),
                              y: cy + CGFloat(sin(150 * .pi / 180)) * (radius - stroke * 1.4))
                Text(tickText).nspFont(radius * 0.12).foregroundColor(NspColors.dim)
                    .position(x: cx + CGFloat(cos(390 * .pi / 180)) * (radius - stroke * 1.4),
                              y: cy + CGFloat(sin(390 * .pi / 180)) * (radius - stroke * 1.4))
            }
        }
        .accessibilityElement(children: .ignore)
        .accessibilityLabel("\(label) \(valueText) \(unit)")
    }

    private var valueText: String {
        if displayValue < 1 { return "0.00" }
        if displayValue >= 1000 { return String(format: "%.0f", displayValue) }
        if displayValue >= 100 { return String(format: "%.1f", displayValue) }
        return String(format: "%.2f", displayValue)
    }

    private var tickText: String {
        String(format: "%.0f", scale)
    }
}

struct GaugeArc: Shape {
    var startAngle: Double
    var sweep: Double

    func path(in rect: CGRect) -> Path {
        var p = Path()
        let center = CGPoint(x: rect.midX, y: rect.midY)
        let radius = min(rect.width, rect.height) / 2
        p.addArc(center: center, radius: radius,
                 startAngle: .degrees(startAngle),
                 endAngle: .degrees(startAngle + max(sweep, 0.01)),
                 clockwise: false)
        return p
    }
}

/// 迷你速度曲线（下载/上传历史采样）
struct SparklineView: View {
    var samples: [Double]
    var color: Color

    var body: some View {
        GeometryReader { geo in
            let maxV = max(samples.max() ?? 1, 1)
            let w = geo.size.width
            let h = geo.size.height
            if samples.count > 1 {
                let step = w / CGFloat(samples.count - 1)
                let pts = samples.enumerated().map { i, v in
                    CGPoint(x: CGFloat(i) * step, y: h - CGFloat(v / maxV) * h)
                }
                ZStack {
                    Path { p in
                        p.move(to: CGPoint(x: 0, y: h))
                        for pt in pts { p.addLine(to: pt) }
                        p.addLine(to: CGPoint(x: w, y: h))
                        p.closeSubpath()
                    }
                    .fill(color.opacity(0.12))

                    Path { p in
                        p.move(to: pts[0])
                        for pt in pts.dropFirst() { p.addLine(to: pt) }
                    }
                    .stroke(color, lineWidth: 2)
                }
            }
        }
    }
}