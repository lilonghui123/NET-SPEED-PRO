import Foundation

/// 多线程分段下载测速（真实 Range 传输，按实际收到的字节累加）
final class DownloadTest: NSObject, URLSessionDataDelegate {

    static let maxThreads = 64

    private let url: String
    private let contentLength: Int64
    private let durationSec: Int
    private let capBytes: Int64

    private var session: URLSession!
    private var workers: [Thread] = []

    private let lock = NSLock()
    private var taskIndex: [Int: Int] = [:]          // taskIdentifier -> worker index
    private var taskSems: [Int: DispatchSemaphore] = [:]
    private var taskCodes: [Int: Int] = [:]

    private let totalBox = Counter()
    private let cursor = Counter()
    private var segSize: Int64 = 8 * 1024 * 1024

    private(set) var targetThreads: Int
    private(set) var perThreadBytes: [Int64] = Array(repeating: 0, count: DownloadTest.maxThreads)
    private(set) var perThreadState: [Int] = Array(repeating: 0, count: DownloadTest.maxThreads)
    private(set) var perThreadSeg: [String] = Array(repeating: "", count: DownloadTest.maxThreads)
    private(set) var segments = 0
    private(set) var errors = 0

    var paused = false
    var stopped = false
    private(set) var finished = false
    private(set) var activeSeconds: Double = 0

    init(url: String, contentLength: Int64, threads: Int, durationSec: Int, capBytes: Int64) {
        self.url = url
        self.contentLength = contentLength
        self.durationSec = durationSec
        self.capBytes = capBytes
        self.targetThreads = min(max(threads, 1), DownloadTest.maxThreads)
        super.init()
        let cfg = URLSessionConfiguration.default
        cfg.httpMaximumConnectionsPerHost = DownloadTest.maxThreads
        cfg.requestCachePolicy = .reloadIgnoringLocalAndRemoteCacheData
        cfg.timeoutIntervalForRequest = 20
        cfg.timeoutIntervalForResource = 90
        self.session = URLSession(configuration: cfg, delegate: self, delegateQueue: nil)
    }

    func bytes() -> Int64 { totalBox.get() }
    func activeCount() -> Int { lock.lock(); defer { lock.unlock() }; return perThreadState.filter { $0 == 1 }.count }
    func threadState(_ i: Int) -> Int { lock.lock(); defer { lock.unlock() }; return perThreadState[i] }
    func threadSegment(_ i: Int) -> String { lock.lock(); defer { lock.unlock() }; return perThreadSeg[i] }
    func threadBytes(_ i: Int) -> Int64 { lock.lock(); defer { lock.unlock() }; return perThreadBytes[i] }

    func setThreads(_ n: Int) { targetThreads = min(max(n, 1), DownloadTest.maxThreads) }

    @discardableResult
    func run() -> Int64 {
        let targetBytes = max(capBytes, 64 * 1024 * 1024)
        segSize = min(8 * 1024 * 1024, max(512 * 1024, targetBytes / Int64(max(targetThreads, 1) * 6)))
        let span = max(1, contentLength - segSize * 4)
        cursor.set(Int64(Double.random(in: 0..<Double(span))) / 4096 * 4096)

        for i in 0..<DownloadTest.maxThreads {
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
        session.invalidateAndCancel()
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
            let start = cursor.addAndGet(segSize)
            if start >= contentLength {
                lock.lock(); perThreadState[index] = 2; lock.unlock()
                Thread.sleep(forTimeInterval: 0.05)
                continue
            }
            let end = min(start + segSize - 1, contentLength - 1)
            lock.lock()
            perThreadState[index] = 1
            perThreadSeg[index] = "\(start / 1_048_576)-\(end / 1_048_576)MB"
            segments += 1
            lock.unlock()

            let got = fetchSegment(start: start, end: end, index: index)
            if got == 0 && stopped { break }
        }
        lock.lock(); perThreadState[index] = 2; lock.unlock()
    }

    /// 拉取一个分段，阻塞直到完成；返回本次实际收到的字节
    private func fetchSegment(start: Int64, end: Int64, index: Int) -> Int64 {
        guard let u = URL(string: url) else { return 0 }
        var req = URLRequest(url: u)
        req.setValue("bytes=\(start)-\(end)", forHTTPHeaderField: "Range")
        req.setValue(NetProbe.userAgent, forHTTPHeaderField: "User-Agent")
        let task = session.dataTask(with: req)
        let sem = DispatchSemaphore(value: 0)
        let before = totalBox.get()

        lock.lock()
        taskIndex[task.taskIdentifier] = index
        taskSems[task.taskIdentifier] = sem
        lock.unlock()

        task.resume()
        _ = sem.wait(timeout: .now() + 30)

        lock.lock()
        let code = taskCodes[task.taskIdentifier] ?? 0
        taskIndex.removeValue(forKey: task.taskIdentifier)
        taskSems.removeValue(forKey: task.taskIdentifier)
        taskCodes.removeValue(forKey: task.taskIdentifier)
        lock.unlock()

        if code != 206 && code != 200 {
            lock.lock(); errors += 1; lock.unlock()
        }
        return totalBox.get() - before
    }

    // MARK: - URLSessionDataDelegate

    func urlSession(_ session: URLSession, dataTask: URLSessionDataTask, didReceive data: Data) {
        totalBox.add(Int64(data.count))
        lock.lock()
        if let idx = taskIndex[dataTask.taskIdentifier] {
            perThreadBytes[idx] += Int64(data.count)
        }
        lock.unlock()
    }

    func urlSession(_ session: URLSession, dataTask: URLSessionDataTask, didReceive response: URLResponse,
                    completionHandler: @escaping (URLSession.ResponseDisposition) -> Void) {
        if let http = response as? HTTPURLResponse {
            lock.lock(); taskCodes[dataTask.taskIdentifier] = http.statusCode; lock.unlock()
        }
        completionHandler(.allow)
    }

    func urlSession(_ session: URLSession, task: URLSessionTask, didCompleteWithError error: Error?) {
        lock.lock()
        if error != nil { errors += 1 }
        let sem = taskSems[task.taskIdentifier]
        lock.unlock()
        sem?.signal()
    }
}

/// 简易线程安全计数器
final class Counter {
    private var value: Int64 = 0
    private let lock = NSLock()
    func get() -> Int64 { lock.lock(); defer { lock.unlock() }; return value }
    func set(_ v: Int64) { lock.lock(); value = v; lock.unlock() }
    func add(_ v: Int64) { lock.lock(); value += v; lock.unlock() }
    @discardableResult
    func addAndGet(_ v: Int64) -> Int64 { lock.lock(); value += v; let r = value; lock.unlock(); return r }
}