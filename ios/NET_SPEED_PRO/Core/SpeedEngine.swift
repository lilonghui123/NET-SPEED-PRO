import Foundation
import Combine

struct ThreadStat: Identifiable {
    let id: Int
    let bps: Double
    let bytes: Int64
    let state: Int
    let seg: String
}

struct SpeedUiState {
    var running = false
    var paused = false
    var phase = "待机"
    var progress: Double = 0
    var downBps: Double = 0
    var upBps: Double = 0
    var avgDown: Double = 0
    var maxDown: Double = 0
    var avgUp: Double = 0
    var maxUp: Double = 0
    var ping: Double = 0
    var jitter: Double = 0
    var loss: Double = 0
    var threads = 8
    var activeThreads = 0
    var bytes: Int64 = 0
    var server = ""
    var finalURL = ""
    var rangeSupported = false
    var contentLength: Int64 = 0
    var netType = ""
    var netDetail = ""
    var unit = Units.mbps
    var downSamples: [Double] = []
    var upSamples: [Double] = []
    var threadStats: [ThreadStat] = []
    var message = ""
    var result: TestResult? = nil
    var reportURL: URL? = nil
}

/// 测速引擎：探测 → 延迟 → 多线程下载 → 多线程上传 → 汇总入库
/// 与 Windows / Android 使用同一套算法、单位与统计口径。
final class SpeedEngine: ObservableObject {
    static let shared = SpeedEngine()

    @Published private(set) var state = SpeedUiState()

    private var dl: DownloadTest?
    private var ul: UploadTest?
    private var pausedFlag = false
    private var stopFlag = false
    private var runningFlag = false
    private let stateQueue = DispatchQueue(label: "netspeedpro.state")

    private init() {}

    func isRunning() -> Bool { runningFlag }

    func setUnit(_ unit: String) {
        update { $0.unit = unit }
    }

    func setThreads(_ n: Int) {
        let v = min(max(n, 1), DownloadTest.maxThreads)
        dl?.setThreads(v)
        ul?.setThreads(v)
        update { $0.threads = v }
    }

    func refreshNetInfo() {
        guard !runningFlag else { return }
        DispatchQueue.global().async {
            Task {
                let info = await NetProbe.netInfo()
                self.update {
                    $0.netType = info.type
                    $0.netDetail = info.detail
                }
            }
        }
    }

    func start(config: TestConfig) {
        guard !runningFlag else { return }
        runningFlag = true
        pausedFlag = false
        stopFlag = false
        var fresh = SpeedUiState()
        fresh.running = true
        fresh.phase = "探测中"
        fresh.threads = config.threads
        fresh.unit = config.unit
        fresh.message = "正在解析测速地址…"
        publish(fresh)

        let t = Thread { [weak self] in self?.runJob(config) }
        t.stackSize = 1024 * 1024
        t.start()
    }

    func pause() {
        guard runningFlag else { return }
        pausedFlag = true
        dl?.paused = true
        ul?.paused = true
        update {
            $0.paused = true
            $0.phase = "已暂停"
        }
    }

    func resume() {
        guard runningFlag else { return }
        pausedFlag = false
        dl?.paused = false
        ul?.paused = false
        update {
            $0.paused = false
            $0.phase = "下载测速"
        }
    }

    func stop() {
        stopFlag = true
        dl?.stopped = true
        ul?.stopped = true
        dl?.paused = false
        ul?.paused = false
    }

    // MARK: - 状态更新（保证主线程刷新 UI）

    private func publish(_ s: SpeedUiState) {
        DispatchQueue.main.async { self.state = s }
    }

    private func update(_ mutate: (inout SpeedUiState) -> Void) {
        DispatchQueue.main.async {
            var s = self.state
            mutate(&s)
            self.state = s
        }
    }

    // MARK: - 主流程（后台线程执行）

    private func runJob(_ cfg: TestConfig) {
        let startedAt = Date()

        let netSem = DispatchSemaphore(value: 0)
        var net = NetInfo(type: "未知网络", detail: "")
        Task {
            net = await NetProbe.netInfo()
            netSem.signal()
        }
        _ = netSem.wait(timeout: .now() + 3)
        update {
            $0.netType = net.type
            $0.netDetail = net.detail
        }

        let targetURL = cfg.downloadUrl.isEmpty ? cfg.url : cfg.downloadUrl
        let probeSem = DispatchSemaphore(value: 0)
        var probe = ProbeInfo(ok: false, message: "探测超时")
        Task {
            probe = await NetProbe.probe(targetURL)
            probeSem.signal()
        }
        _ = probeSem.wait(timeout: .now() + 25)

        guard probe.ok else {
            update {
                $0.running = false
                $0.phase = "失败"
                $0.message = probe.message
            }
            runningFlag = false
            return
        }

        var threads = cfg.threads
        if cfg.autoThreads {
            if probe.handshakeMs < 120 { threads = 16 }
            else if probe.handshakeMs < 400 { threads = 8 }
            else { threads = 4 }
        }
        threads = min(max(threads, 1), DownloadTest.maxThreads)

        let (host, port) = NetProbe.hostPort(probe.finalURL)
        let pingSem = DispatchSemaphore(value: 0)
        var ping = 0.0, jitter = 0.0, loss = 0.0
        Task {
            let r = await NetProbe.latency(host: host, port: port)
            ping = r.0
            jitter = r.1
            loss = r.2
            pingSem.signal()
        }
        _ = pingSem.wait(timeout: .now() + 20)

        update {
            $0.phase = "下载测速"
            $0.ping = ping
            $0.jitter = jitter
            $0.loss = loss
            $0.server = probe.finalURL
            $0.finalURL = probe.finalURL
            $0.rangeSupported = probe.rangeSupported
            $0.contentLength = probe.contentLength
            $0.threads = threads
            $0.message = probe.message
        }

        let capBytes = Int64(cfg.capMb) * 1024 * 1024

        // ---------- 下载 ----------
        let d = DownloadTest(url: probe.finalURL, contentLength: probe.contentLength,
                             threads: threads, durationSec: cfg.durationSec, capBytes: capBytes)
        self.dl = d
        let dlThread = Thread { d.run() }
        dlThread.start()
        let dlPeak = sampleLoop(download: d, capBytes: capBytes)
        waitFor(dlThread, timeout: 4)
        let dlBytes = d.bytes()
        let dlAvg = Units.bps(bytes: dlBytes, seconds: d.activeSeconds)
        self.dl = nil

        if stopFlag {
            finish(cfg: cfg, probe: probe, ping: ping, jitter: jitter, loss: loss, threads: threads,
                   dlAvg: dlAvg, dlPeak: dlPeak, ulAvg: 0, ulPeak: 0,
                   dlBytes: dlBytes, ulBytes: 0, startedAt: startedAt, cancelled: true)
            return
        }

        // ---------- 上传 ----------
        var ulAvg = 0.0
        var ulPeak = 0.0
        var ulBytes: Int64 = 0
        let upSem = DispatchSemaphore(value: 0)
        var upOK = false
        var upMsg = ""
        Task {
            let r = await UploadTest.checkEndpoint(cfg.uploadUrl)
            upOK = r.0
            upMsg = r.1
            upSem.signal()
        }
        _ = upSem.wait(timeout: .now() + 20)

        if upOK {
            update {
                $0.phase = "上传测速"
                $0.upSamples = []
                $0.message = upMsg
            }
            let u = UploadTest(endpoint: cfg.uploadUrl, threads: threads,
                               durationSec: cfg.durationSec, capBytes: capBytes)
            self.ul = u
            let ulThread = Thread { u.run() }
            ulThread.start()
            ulPeak = sampleLoop(upload: u)
            waitFor(ulThread, timeout: 4)
            ulBytes = u.bytes()
            ulAvg = Units.bps(bytes: ulBytes, seconds: u.activeSeconds)
            self.ul = nil
        } else {
            update { $0.message = "上传接口不可用：\(upMsg)" }
        }

        finish(cfg: cfg, probe: probe, ping: ping, jitter: jitter, loss: loss, threads: threads,
               dlAvg: dlAvg, dlPeak: dlPeak, ulAvg: ulAvg, ulPeak: ulPeak,
               dlBytes: dlBytes, ulBytes: ulBytes, startedAt: startedAt, cancelled: stopFlag)
    }

    private func waitFor(_ thread: Thread, timeout: TimeInterval) {
        let deadline = Date().addingTimeInterval(timeout)
        while thread.isExecuting && Date() < deadline {
            Thread.sleep(forTimeInterval: 0.05)
        }
    }

    private func sampleLoop(download d: DownloadTest, capBytes: Int64) -> Double {
        var prevBytes: Int64 = 0
        var prevAt = Date()
        var peak = 0.0
        var accSum = 0.0
        var accTicks = 0
        var window: [(Date, Int64)] = []
        var prevThread = [Int64](repeating: 0, count: DownloadTest.maxThreads)

        while !stopFlag {
            if d.finished { break }
            Thread.sleep(forTimeInterval: 0.2)
            let now = Date()
            let total = d.bytes()
            if pausedFlag {
                prevBytes = total
                prevAt = now
                continue
            }
            let dt = max(now.timeIntervalSince(prevAt), 0.001)
            let inst = Double(total - prevBytes) / dt
            prevBytes = total
            prevAt = now

            window.append((now, total))
            while window.count > 5 { window.removeFirst() }
            let first = window[0]
            let winSec = max(now.timeIntervalSince(first.0), 0.001)
            let smooth = window.count > 1 ? Double(total - first.1) / winSec : inst
            if smooth > peak { peak = smooth }
            accSum += smooth
            accTicks += 1

            let target = d.targetThreads
            var stats: [ThreadStat] = []
            for i in 0..<target {
                let b = d.threadBytes(i)
                let dB = Double(b - prevThread[i])
                prevThread[i] = b
                stats.append(ThreadStat(id: i + 1, bps: dB / dt, bytes: b,
                                        state: d.threadState(i), seg: d.threadSegment(i)))
            }
            let avg = accTicks > 0 ? accSum / Double(accTicks) : 0
            let pct = min(max(Double(total) / Double(max(capBytes, 1)), 0), 1)
            let active = stats.filter { $0.state == 1 }.count

            update {
                $0.running = true
                $0.phase = self.pausedFlag ? "已暂停" : "下载测速"
                $0.downBps = smooth
                $0.avgDown = avg
                $0.maxDown = max($0.maxDown, peak)
                $0.progress = pct
                $0.bytes = total
                $0.activeThreads = active
                $0.threadStats = stats
                $0.downSamples = Array(($0.downSamples + [smooth]).suffix(90))
            }
        }
        return peak
    }

    private func sampleLoop(upload u: UploadTest) -> Double {
        var prevBytes: Int64 = 0
        var prevAt = Date()
        var peak = 0.0
        var accSum = 0.0
        var accTicks = 0
        var window: [(Date, Int64)] = []
        var prevThread = [Int64](repeating: 0, count: UploadTest.maxThreads)

        while !stopFlag {
            if u.finished { break }
            Thread.sleep(forTimeInterval: 0.2)
            let now = Date()
            let total = u.bytes()
            if pausedFlag {
                prevBytes = total
                prevAt = now
                continue
            }
            let dt = max(now.timeIntervalSince(prevAt), 0.001)
            let inst = Double(total - prevBytes) / dt
            prevBytes = total
            prevAt = now

            window.append((now, total))
            while window.count > 5 { window.removeFirst() }
            let first = window[0]
            let winSec = max(now.timeIntervalSince(first.0), 0.001)
            let smooth = window.count > 1 ? Double(total - first.1) / winSec : inst
            if smooth > peak { peak = smooth }
            accSum += smooth
            accTicks += 1

            let target = u.targetThreads
            var stats: [ThreadStat] = []
            for i in 0..<target {
                let b = u.threadBytes(i)
                let dB = Double(b - prevThread[i])
                prevThread[i] = b
                stats.append(ThreadStat(id: i + 1, bps: dB / dt, bytes: b,
                                        state: u.threadState(i), seg: ""))
            }
            let avg = accTicks > 0 ? accSum / Double(accTicks) : 0
            let active = stats.filter { $0.state == 1 }.count

            update {
                $0.running = true
                $0.phase = self.pausedFlag ? "已暂停" : "上传测速"
                $0.upBps = smooth
                $0.avgUp = avg
                $0.maxUp = max($0.maxUp, peak)
                $0.bytes = total
                $0.activeThreads = active
                $0.threadStats = stats
                $0.upSamples = Array(($0.upSamples + [smooth]).suffix(90))
            }
        }
        return peak
    }

    private func finish(cfg: TestConfig, probe: ProbeInfo,
                        ping: Double, jitter: Double, loss: Double, threads: Int,
                        dlAvg: Double, dlPeak: Double, ulAvg: Double, ulPeak: Double,
                        dlBytes: Int64, ulBytes: Int64,
                        startedAt: Date, cancelled: Bool) {
        let seconds = Date().timeIntervalSince(startedAt)
        let fmt = DateFormatter()
        fmt.dateFormat = "yyyy-MM-dd HH:mm:ss"
        let result = TestResult(
            time: fmt.string(from: Date()),
            server: probe.finalURL,
            finalURL: probe.finalURL,
            dlAvg: dlAvg, dlMax: dlPeak,
            ulAvg: ulAvg, ulMax: ulPeak,
            ping: ping, jitter: jitter, loss: loss,
            threads: threads,
            duration: (seconds * 10).rounded() / 10,
            bytesDl: dlBytes, bytesUl: ulBytes,
            netType: state.netType,
            rangeSupported: probe.rangeSupported,
            contentLength: probe.contentLength,
            cancelled: cancelled
        )
        if !cancelled {
            HistoryStore.shared.save(result)
        }
        let html = HistoryStore.shared.htmlReport([result])
        let tmp = FileManager.default.temporaryDirectory
            .appendingPathComponent("NET_SPEED_PRO_Report_\(Int(Date().timeIntervalSince1970)).html")
        let reportURL: URL? = (try? html.write(to: tmp, atomically: true, encoding: .utf8)) != nil ? tmp : nil

        update {
            $0.running = false
            $0.paused = false
            $0.phase = cancelled ? "已停止" : "完成"
            $0.downBps = 0
            $0.upBps = 0
            $0.avgDown = dlAvg
            $0.maxDown = dlPeak
            $0.avgUp = ulAvg
            $0.maxUp = ulPeak
            $0.progress = cancelled ? $0.progress : 1
            $0.threadStats = []
            $0.activeThreads = 0
            $0.result = result
            $0.reportURL = reportURL
            $0.message = cancelled ? "测速已停止" : "测速完成，结果已保存到历史"
        }
        runningFlag = false
    }
}