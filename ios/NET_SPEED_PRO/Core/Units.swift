import Foundation

/// 与 Windows / Android 完全一致的单位换算与格式化口径
enum Units {
    static let mbps = "Mbps"
    static let mbPerSec = "MB/s"
    static let kbPerSec = "KB/s"

    static func fromBps(_ bps: Double, unit: String) -> Double {
        switch unit {
        case mbps: return bps * 8.0 / 1_000_000.0
        case mbPerSec: return bps / 1_048_576.0
        default: return bps / 1024.0
        }
    }

    static func fmtSpeed(_ bps: Double, _ unit: String) -> String {
        let v = fromBps(bps, unit: unit)
        if v >= 100 { return String(format: "%.1f", v) }
        return String(format: "%.2f", v)
    }

    static func speedText(_ bps: Double, _ unit: String) -> String {
        "\(fmtSpeed(bps, unit)) \(unit)"
    }

    static func fmtBytes(_ bytes: Int64) -> String {
        if bytes < 1024 { return "\(bytes) B" }
        let kb = Double(bytes) / 1024.0
        if kb < 1024 { return String(format: "%.1f KB", kb) }
        let mb = kb / 1024.0
        if mb < 1024 { return String(format: "%.1f MB", mb) }
        return String(format: "%.2f GB", mb / 1024.0)
    }

    static func bps(bytes: Int64, seconds: Double) -> Double {
        guard seconds > 0 else { return 0 }
        return Double(bytes) / seconds
    }
}