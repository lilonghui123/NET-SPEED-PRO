import Foundation

/// 多线程上传测速：固定长度请求体（避免长连接被服务端掐断），仅统计 2xx 确认的字节
final class UploadTest {

    static let maxThreads = 64

    private let endpoint: String
    private let durationSec: Int
    private let capBytes: Int64

    private var workers: [Thread] = []
    private let totalBox = Counter()
    private var chunk: Int

    private let lock = NSLock()
    private(set) var targetThreads: Int
    private(set) var perThreadBytes: [Int64] = Array(repeating: 0, count: UploadTest.maxThreads)
    private(set) var perThreadState: [Int] = Array(repeating: 0, count: UploadTest.maxThreads)
    private(set) var errors = 0
    private(set) var requests = 0

    var paused = false
    var stopped = false
    private(set) var finished = false
    private(set) var activeSeconds: Double = 0

    /// 真实上传 payload：固定长度、内容可压缩度低，避免被中间层压缩导致虚高
    private lazy var payloadPool: Data = {
        let size = 8 * 1024 * 1024
        var data = Data(count: size)
        data.withUnsafeMutableBytes { raw in
            guard let base = raw.baseAddress?.assumingMemoryBound(to: UInt8.self) else { return }
            var seed: UInt64 = 0x9E3779B97F4A7C15
            for i in 0..<size {
                seed = seed &* 6364136223846793005 &+ 1442695040888963407
                base[i] = UInt8(truncatingIfNeeded: seed >> 33)
            }
        }
        return data
    }()

    init(endpoint: String, threads: Int, durationSec: Int, capBytes: Int64) {
        self.endpoint = endpoint
        self.durationSec = durationSec
        self.capBytes = capBytes
        self.targetThreads = min(max(threads, 1), UploadTest.maxThreads)
        self.chunk = 1024 * 1024
    }

    func bytes() -> Int64 { totalBox.get() }
    func activeCount() -> Int { lock.lock(); defer { lock.unlock() }; return perThreadState.filter { $0 == 1 }.count }
    func threadState(_ i: Int) -> Int { lock.lock(); defer { lock.unlock() }; return perThreadState[i] }
    func threadBytes(_ i: Int) -> Int64 { lock.lock(); defer { lock.unlock() }; return perThreadBytes[i] }
    func setThreads(_ n: Int) { targetThreads = min(max(n, 1), UploadTest.maxThreads) }

    /// 上传接口可用性：64KB 探测，要求 2xx
    static func checkEndpoint(_ endpoint: String) async -> (Bool, String) {
        guard let url = URL(string: endpoint) else { return (false, "地址格式不正确") }
        var req = URLRequest(url: url)
        req.httpMethod = "POST"
        req.setValue("application/octet-stream", forHTTPHeaderField: "Content-Type")
        req.setValue(NetProbe.userAgent, forHTTPHeaderField: "User-Agent")
        req.httpBody = Data(repeating: 0x5A, count: 64 * 1024)
        req.timeoutInterval = 15
        do {
            let (_, resp) = try await URLSession.shared.data(for: req)
            guard let http = resp as? HTTPURLResponse else { return (false, "非 HTTP 响应") }
            return (200...299).contains(http.statusCode)
                ? (true, "可用（HTTP \(http.statusCode)）")
                : (false, "服务器返回 HTTP \(http.statusCode)")
        } catch {
            return (false, "连接失败：\(error.localizedDescription)")
        }
    }

    @discardableResult
    func run() -> Int64 {
        for i in 0..<UploadTest.maxThreads {
            let t = Thread { [weak self] in self?.worker(i) }
            t.stackSize = 512 * 1024
            t.start()
            workers.append(t)
        }
        let start = Date()
        var last = start
        while true {
            Thread.sleep(forTimeInterval: 0.05)
            let now = Date()
            if !paused { activeSeconds += now.timeIntervalSince(last) }
            last = now
            if stopped { break }
            if totalBox.get() >= capBytes { break }
            if activeSeconds >= Double(durationSec) { break }
        }
        stopped = true
        finished = true
        return totalBox.get()
    }

    private func worker(_ index: Int) {
        while !stopped {
            if index >= targetThreads {
                lock.lock(); perThreadState[index] = 0; lock.unlock()
                Thread.sleep(forTimeInterval: 0.02)
                continue
            }
            if paused {
                Thread.sleep(forTimeInterval: 0.03)
                continue
            }
            let size = min(max(chunk, 256 * 1024), 8 * 1024 * 1024)
            let body = payloadPool.prefix(size)
            guard let url = URL(string: endpoint) else { break }
            var req = URLRequest(url: url)
            req.httpMethod = "POST"
            req.setValue("application/octet-stream", forHTTPHeaderField: "Content-Type")
            req.setValue(NetProbe.userAgent, forHTTPHeaderField: "User-Agent")
            req.timeoutInterval = 20

            lock.lock(); perThreadState[index] = 1; lock.unlock()
            let t0 = Date()
            let sem = DispatchSemaphore(value: 0)
            var code = 0
            let task = URLSession.shared.uploadTask(with: req, from: Data(body)) { _, resp, _ in
                code = (resp as? HTTPURLResponse)?.statusCode ?? 0
                sem.signal()
            }
            task.resume()
            _ = sem.wait(timeout: .now() + 25)
            let sec = Date().timeIntervalSince(t0)
            lock.lock(); perThreadState[index] = 0; requests += 1; lock.unlock()

            if (200...299).contains(code) {
                totalBox.add(Int64(size))
                lock.lock(); perThreadBytes[index] += Int64(size); lock.unlock()
                // 自适应请求体：目标单请求 0.5 秒左右
                if sec > 0.05 {
                    if sec < 0.35 && size < 8 * 1024 * 1024 {
                        chunk = min(8 * 1024 * 1024, size * 2)
                    } else if sec > 1.2 && size > 256 * 1024 {
                        chunk = max(256 * 1024, size / 2)
                    }
                }
            } else {
                lock.lock(); errors += 1; lock.unlock()
            }
        }
        lock.lock(); perThreadState[index] = 2; lock.unlock()
    }
}