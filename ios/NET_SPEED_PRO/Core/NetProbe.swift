import Foundation
import Network

/// 探测结果：最终地址、是否支持 Range、总长度、握手耗时
struct ProbeInfo {
    var ok: Bool
    var message: String
    var finalURL: String = ""
    var contentLength: Int64 = 0
    var rangeSupported: Bool = false
    var contentType: String = ""
    var handshakeMs: Double = 0
}

struct NetInfo {
    var type: String
    var detail: String
}

enum NetProbe {

    static let userAgent = "NetSpeedPro/1.0 (iOS)"

    /// 与 Android / Windows 一致的探测：带 Range 请求，跟随 302，读取 Content-Range 总长
    static func probe(_ urlString: String) async -> ProbeInfo {
        guard let url = URL(string: urlString) else {
            return ProbeInfo(ok: false, message: "地址格式不正确")
        }
        var req = URLRequest(url: url)
        req.setValue("bytes=0-0", forHTTPHeaderField: "Range")
        req.setValue(userAgent, forHTTPHeaderField: "User-Agent")
        req.timeoutInterval = 15

        let t0 = Date()
        do {
            let (data, resp) = try await URLSession.shared.data(for: req)
            let ms = Date().timeIntervalSince(t0) * 1000
            guard let http = resp as? HTTPURLResponse else {
                return ProbeInfo(ok: false, message: "非 HTTP 响应")
            }
            let finalURL = http.url?.absoluteString ?? urlString
            let contentRange = http.value(forHTTPHeaderField: "Content-Range")
            let acceptRanges = http.value(forHTTPHeaderField: "Accept-Ranges")
            let lenHeader = Int64(http.value(forHTTPHeaderField: "Content-Length") ?? "0") ?? 0
            var total = lenHeader
            if let cr = contentRange, let slash = cr.lastIndex(of: "/") {
                total = Int64(cr[cr.index(after: slash)...]) ?? lenHeader
            }
            let rangeOK = (http.statusCode == 206 && contentRange != nil) ||
                (acceptRanges?.lowercased().contains("bytes") ?? false)
            _ = data.count
            if !(200...299).contains(http.statusCode) {
                return ProbeInfo(ok: false, message: "服务器返回 HTTP \(http.statusCode)", finalURL: finalURL)
            }
            return ProbeInfo(
                ok: true,
                message: rangeOK ? "支持分段传输" : "服务器未启用 Range，将单线程下载",
                finalURL: finalURL,
                contentLength: total,
                rangeSupported: rangeOK,
                contentType: http.value(forHTTPHeaderField: "Content-Type") ?? "",
                handshakeMs: ms
            )
        } catch {
            return ProbeInfo(ok: false, message: "连接失败：\(error.localizedDescription)")
        }
    }

    /// 用 TCP 建连耗时测 Ping/Jitter/丢包（与 Windows 版同一算法：10 次采样）
    static func latency(host: String, port: UInt16, samples: Int = 10) async -> (Double, Double, Double) {
        var times: [Double] = []
        var fails = 0
        for _ in 0..<samples {
            let t0 = Date()
            let ok: Bool = await withCheckedContinuation { (cont: CheckedContinuation<Bool, Never>) in
                let conn = NWConnection(
                    host: NWEndpoint.Host(host),
                    port: NWEndpoint.Port(rawValue: port) ?? .https,
                    using: .tcp
                )
                var resumed = false
                conn.stateUpdateHandler = { state in
                    guard !resumed else { return }
                    switch state {
                    case .ready:
                        resumed = true
                        conn.cancel()
                        cont.resume(returning: true)
                    case .failed, .cancelled:
                        resumed = true
                        cont.resume(returning: false)
                    default:
                        break
                    }
                }
                conn.start(queue: .global(qos: .userInitiated))
                DispatchQueue.global().asyncAfter(deadline: .now() + 3) {
                    if !resumed {
                        resumed = true
                        conn.cancel()
                        cont.resume(returning: false)
                    }
                }
            }
            if ok {
                times.append(Date().timeIntervalSince(t0) * 1000)
            } else {
                fails += 1
            }
            try? await Task.sleep(nanoseconds: 120_000_000)
        }
        let ping = times.isEmpty ? 0 : times.reduce(0, +) / Double(times.count)
        var jitter = 0.0
        if times.count > 1 {
            var sum = 0.0
            for i in 1..<times.count { sum += abs(times[i] - times[i - 1]) }
            jitter = sum / Double(times.count - 1)
        }
        let loss = Double(fails) / Double(max(1, samples)) * 100.0
        return (ping, jitter, loss)
    }

    static func hostPort(_ urlString: String) -> (String, UInt16) {
        guard let url = URL(string: urlString), let host = url.host else { return ("", 443) }
        let port = UInt16(url.port ?? (url.scheme == "http" ? 80 : 443))
        return (host, port)
    }

    static func netInfo() async -> NetInfo {
        let monitor = NWPathMonitor()
        let sem = DispatchSemaphore(value: 0)
        var info = NetInfo(type: "未知网络", detail: "")
        monitor.pathUpdateHandler = { path in
            if path.status != .satisfied {
                info = NetInfo(type: "离线", detail: "无可用网络连接")
            } else if path.usesInterfaceType(.wifi) {
                info = NetInfo(type: "WiFi", detail: path.isExpensive ? "WiFi（按流量计费）" : "WiFi")
            } else if path.usesInterfaceType(.cellular) {
                info = NetInfo(type: "蜂窝网络", detail: path.isExpensive ? "蜂窝网络（计费）" : "蜂窝网络")
            } else if path.usesInterfaceType(.wiredEthernet) {
                info = NetInfo(type: "有线网络", detail: "Ethernet")
            } else {
                info = NetInfo(type: "其他网络", detail: "未知接口")
            }
            sem.signal()
        }
        monitor.start(queue: .global())
        _ = sem.wait(timeout: .now() + 2)
        monitor.cancel()
        return info
    }

    static func session(threads: Int) -> URLSession {
        let cfg = URLSessionConfiguration.default
        cfg.httpMaximumConnectionsPerHost = max(1, threads)
        cfg.requestCachePolicy = .reloadIgnoringLocalAndRemoteCacheData
        cfg.timeoutIntervalForRequest = 20
        cfg.timeoutIntervalForResource = 60
        return URLSession(configuration: cfg)
    }
}