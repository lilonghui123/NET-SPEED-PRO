import Foundation

/// 与 Windows / Android 相同的配置项
struct TestConfig: Codable, Equatable {
    var url: String = "https://url.163.com/MN2"
    var downloadUrl: String = ""
    var uploadUrl: String = "https://speed.cloudflare.com/__up"
    var threads: Int = 8
    var durationSec: Int = 10
    var capMb: Int = 200
    var unit: String = Units.mbps
    var autoThreads: Bool = true
}

enum SettingsStore {
    private static let key = "netspeedpro.config"

    static func load() -> TestConfig {
        guard let data = UserDefaults.standard.data(forKey: key),
              let cfg = try? JSONDecoder().decode(TestConfig.self, from: data) else {
            return TestConfig()
        }
        return cfg
    }

    static func save(_ cfg: TestConfig) {
        if let data = try? JSONEncoder().encode(cfg) {
            UserDefaults.standard.set(data, forKey: key)
        }
    }
}