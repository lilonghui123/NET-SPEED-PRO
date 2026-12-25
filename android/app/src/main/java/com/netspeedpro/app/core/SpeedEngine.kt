package com.netspeedpro.app.core

import android.content.Context
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import kotlin.math.max
import kotlin.math.roundToInt

data class ThreadStat(
    val index: Int,
    val bps: Double,
    val bytes: Long,
    val state: Int,
    val seg: String
)

data class TestConfig(
    val url: String = "https://url.163.com/MN2",
    val downloadUrl: String = "",
    val uploadUrl: String = "https://speed.cloudflare.com/__up",
    val threads: Int = 8,
    val durationSec: Int = 10,
    val capMb: Int = 200,
    val unit: String = Units.MBPS,
    val autoThreads: Boolean = true
)

/**
 * 压力测试配置：数据量上限按 GB、时长上限按秒，二者先到先停。
 * 档位之外允许自定义，范围见常量。
 */
data class StressConfig(
    val capGb: Double = 5.0,
    val durationSec: Int = 300,
    val threads: Int = 16,
    val direction: String = DIR_DOWN
) {
    companion object {
        const val DIR_DOWN = "down"
        const val DIR_UP = "up"

        const val MIN_CAP_GB = 0.5
        const val MAX_CAP_GB = 12.0
        const val MIN_SEC = 30
        const val MAX_SEC = 7200

        val CAP_PRESETS = listOf(1.0, 2.0, 5.0, 10.0)
        val SEC_PRESETS = listOf(60, 300, 600, 1800)

        fun capBytes(gb: Double): Long =
            (gb.coerceIn(MIN_CAP_GB, MAX_CAP_GB) * 1024.0 * 1024.0 * 1024.0).toLong()
    }
}

data class TestResult(
    val time: String,
    val server: String,
    val finalUrl: String,
    val dlAvg: Double,
    val dlMax: Double,
    val ulAvg: Double,
    val ulMax: Double,
    val ping: Double,
    val jitter: Double,
    val loss: Double,
    val threads: Int,
    val duration: Double,
    val bytesDl: Long,
    val bytesUl: Long,
    val netType: String,
    val rangeSupported: Boolean,
    val contentLength: Long,
    val cancelled: Boolean,
    val kind: String = KIND_SPEED
) {
    companion object {
        const val KIND_SPEED = "speed"
        const val KIND_STRESS = "stress"
    }
}

data class SpeedUiState(
    val running: Boolean = false,
    val paused: Boolean = false,
    val phase: String = "待机",
    val progress: Float = 0f,
    val downBps: Double = 0.0,
    val upBps: Double = 0.0,
    val avgDown: Double = 0.0,
    val maxDown: Double = 0.0,
    val avgUp: Double = 0.0,
    val maxUp: Double = 0.0,
    val ping: Double = 0.0,
    val jitter: Double = 0.0,
    val loss: Double = 0.0,
    val threads: Int = 8,
    val activeThreads: Int = 0,
    val bytes: Long = 0,
    val server: String = "",
    val finalUrl: String = "",
    val rangeSupported: Boolean = false,
    val contentLength: Long = 0,
    val netType: String = "",
    val netDetail: String = "",
    val unit: String = Units.MBPS,
    val downSamples: List<Float> = emptyList(),
    val upSamples: List<Float> = emptyList(),
    val threadStats: List<ThreadStat> = emptyList(),
    val elapsed: Double = 0.0,
    val message: String = "",
    val result: TestResult? = null,
    // ---------- 压力测试 ----------
    val stressMode: Boolean = false,
    val stressCapBytes: Long = 0,
    val stressTargetSec: Int = 0,
    val stressElapsed: Double = 0.0,
    val stressDirection: String = StressConfig.DIR_DOWN
)

/**
 * 测速引擎：与 Windows 版同样的流程与口径
 * 探测 → 延迟 → 多线程下载 → 多线程上传 → 汇总入库
 */
object SpeedEngine {

    private val _state = MutableStateFlow(SpeedUiState())
    val state: StateFlow<SpeedUiState> = _state.asStateFlow()

    private var worker: Thread? = null
    private var dl: DownloadTest? = null
    private var ul: UploadTest? = null
    @Volatile private var stopFlag = false
    @Volatile private var pausedFlag = false

    fun isRunning(): Boolean = worker?.isAlive == true

    fun start(context: Context, config: TestConfig, onDone: (TestResult) -> Unit = {}) {
        if (isRunning()) return
        stopFlag = false
        pausedFlag = false
        val net = NetProbe.netInfo(context)
        _state.value = SpeedUiState(
            running = true,
            phase = "探测中",
            threads = config.threads,
            unit = config.unit,
            server = config.downloadUrl.ifBlank { config.url },
            netType = net.type,
            netDetail = net.detail,
            message = "正在解析测速地址…"
        )
        worker = Thread({ runJob(context, config, onDone) }, "speed-engine").also { it.start() }
    }

    /**
     * 压力测试：按设定的数据量上限（GB）与时长上限（秒）持续真实传输，先到者结束。
     * 与普通测速共用探针、延迟采样与历史库，只是参数与展示口径不同。
     */
    fun startStress(context: Context, cfg: StressConfig, onDone: (TestResult) -> Unit = {}) {
        if (isRunning()) return
        stopFlag = false
        pausedFlag = false
        val base = SettingsStore.load(context)
        val net = NetProbe.netInfo(context)
        val capBytes = StressConfig.capBytes(cfg.capGb)
        _state.value = SpeedUiState(
            running = true,
            phase = "探测中",
            threads = cfg.threads.coerceIn(1, DownloadTest.MAX_THREADS),
            unit = base.unit,
            server = base.downloadUrl.ifBlank { base.url },
            netType = net.type,
            netDetail = net.detail,
            message = "正在解析测速地址…",
            stressMode = true,
            stressCapBytes = capBytes,
            stressTargetSec = cfg.durationSec,
            stressDirection = cfg.direction
        )
        worker = Thread({ runStressJob(context, cfg, base, onDone) }, "stress-engine").also { it.start() }
    }

    fun pause() {
        pausedFlag = true
        dl?.paused = true
        ul?.paused = true
        _state.value = _state.value.copy(paused = true, phase = "已暂停")
    }

    fun resume() {
        pausedFlag = false
        dl?.paused = false
        ul?.paused = false
        _state.value = _state.value.copy(paused = false, phase = "测速中")
    }

    fun stop() {
        stopFlag = true
        dl?.stopped = true
        ul?.stopped = true
        dl?.paused = false
        ul?.paused = false
    }

    fun setThreads(n: Int) {
        val v = n.coerceIn(1, DownloadTest.MAX_THREADS)
        dl?.setThreads(v)
        ul?.setThreads(v)
        _state.value = _state.value.copy(threads = v)
    }

    private fun runJob(context: Context, cfg: TestConfig, onDone: (TestResult) -> Unit) {
        val startedAt = System.currentTimeMillis()
        try {
            val client = NetProbe.defaultClient(cfg.threads)
            val targetUrl = cfg.downloadUrl.ifBlank { cfg.url }
            val probe = NetProbe.probe(client, targetUrl)
            if (!probe.ok) {
                _state.value = _state.value.copy(
                    running = false, phase = "失败",
                    message = probe.message, server = targetUrl
                )
                return
            }

            // 自动线程优化：低延迟高带宽时用更多线程，移动网络保守一些
            var threads = cfg.threads
            if (cfg.autoThreads) {
                threads = when {
                    probe.handshakeMs < 120 -> 16
                    probe.handshakeMs < 400 -> 8
                    else -> 4
                }
            }
            threads = threads.coerceIn(1, DownloadTest.MAX_THREADS)

            val (host, port) = NetProbe.hostPort(probe.finalUrl)
            val (ping, jitter, loss) = NetProbe.latency(host, port, 10)

            _state.value = _state.value.copy(
                phase = "下载测速",
                ping = ping, jitter = jitter, loss = loss,
                server = probe.finalUrl, finalUrl = probe.finalUrl,
                rangeSupported = probe.rangeSupported,
                contentLength = probe.contentLength,
                threads = threads,
                message = "已解析最终地址，开始多线程下载"
            )

            // ---------- 下载 ----------
            val capBytes = cfg.capMb.toLong() * 1024 * 1024
            val d = DownloadTest(probe.finalUrl, probe.contentLength, threads, cfg.durationSec, capBytes)
            dl = d
            val dlThread = Thread({ d.run() }, "dl-run")
            dlThread.start()
            val dlPeak = sampleLoop(d, "下载", capBytes, isDownload = true)
            dlThread.join(3000)
            val dlBytes = d.bytes()
            val dlSec = d.activeNanos / 1e9
            val dlAvg = if (dlSec > 0) dlBytes / dlSec else 0.0
            dl = null

            if (stopFlag) {
                finish(context, cfg, probe, ping, jitter, loss, threads, dlAvg, dlPeak, 0.0, 0.0,
                    dlBytes, 0L, startedAt, cancelled = true, onDone = onDone)
                return
            }

            // ---------- 上传 ----------
            var ulAvg = 0.0
            var ulPeak = 0.0
            var ulBytes = 0L
            val (okUp, upMsg) = UploadTest.checkEndpoint(cfg.uploadUrl)
            if (okUp) {
                _state.value = _state.value.copy(
                    phase = "上传测速", upSamples = emptyList(),
                    message = "上传接口可用，开始多线程上传"
                )
                val u = UploadTest(cfg.uploadUrl, threads, cfg.durationSec, capBytes)
                ul = u
                val ulThread = Thread({ u.run() }, "ul-run")
                ulThread.start()
                ulPeak = sampleLoop(u, "上传", capBytes, isDownload = false)
                ulThread.join(3000)
                ulBytes = u.bytes()
                val ulSec = u.activeNanos / 1e9
                ulAvg = if (ulSec > 0) ulBytes / ulSec else 0.0
                ul = null
            } else {
                _state.value = _state.value.copy(message = "上传接口不可用：$upMsg")
            }

            finish(context, cfg, probe, ping, jitter, loss, threads,
                dlAvg, dlPeak, ulAvg, ulPeak, dlBytes, ulBytes, startedAt,
                cancelled = stopFlag, onDone = onDone)

        } catch (e: Exception) {
            _state.value = _state.value.copy(
                running = false, phase = "失败",
                message = "测速失败：${e.message ?: e.javaClass.simpleName}"
            )
        } finally {
            dl = null
            ul = null
        }
    }

    /**
     * 压力测试任务：只跑一个方向（下载或上传），按 GB 数据量上限与秒级时长上限持续传输。
     * 分段游标开启回绕，源文件小于目标数据量时也能继续吃满链路。
     */
    private fun runStressJob(
        context: Context,
        cfg: StressConfig,
        base: TestConfig,
        onDone: (TestResult) -> Unit
    ) {
        val startedAt = System.currentTimeMillis()
        val capBytes = StressConfig.capBytes(cfg.capGb)
        val targetSec = cfg.durationSec.coerceIn(StressConfig.MIN_SEC, StressConfig.MAX_SEC)
        val threads = cfg.threads.coerceIn(1, DownloadTest.MAX_THREADS)
        val uploadDir = cfg.direction == StressConfig.DIR_UP
        try {
            val client = NetProbe.defaultClient(threads)
            val targetUrl = base.downloadUrl.ifBlank { base.url }
            val probe = NetProbe.probe(client, targetUrl)
            if (!probe.ok) {
                _state.value = _state.value.copy(
                    running = false, phase = "失败",
                    message = probe.message, server = targetUrl
                )
                return
            }

            val (host, port) = NetProbe.hostPort(probe.finalUrl)
            val (ping, jitter, loss) = NetProbe.latency(host, port, 10)

            _state.value = _state.value.copy(
                phase = if (uploadDir) "上传压测" else "下载压测",
                ping = ping, jitter = jitter, loss = loss,
                server = probe.finalUrl, finalUrl = probe.finalUrl,
                rangeSupported = probe.rangeSupported,
                contentLength = probe.contentLength,
                threads = threads,
                message = "目标 ${Units.fmtBytes(capBytes)} · 上限 ${targetSec} 秒 · ${threads} 线程"
            )

            var avg = 0.0
            var peak = 0.0
            var bytes = 0L

            if (!uploadDir) {
                val d = DownloadTest(
                    probe.finalUrl, probe.contentLength, threads, targetSec, capBytes,
                    loopOnEnd = true
                )
                dl = d
                val dlThread = Thread({ d.run() }, "stress-dl")
                dlThread.start()
                peak = sampleLoop(d, "下载", capBytes, isDownload = true, targetSec = targetSec)
                dlThread.join(3000)
                bytes = d.bytes()
                val sec = d.activeNanos / 1e9
                avg = if (sec > 0) bytes / sec else 0.0
                dl = null
            } else {
                val (okUp, upMsg) = UploadTest.checkEndpoint(base.uploadUrl)
                if (!okUp) {
                    _state.value = _state.value.copy(
                        running = false, phase = "失败",
                        message = "上传接口不可用：$upMsg"
                    )
                    return
                }
                val u = UploadTest(base.uploadUrl, threads, targetSec, capBytes)
                ul = u
                val ulThread = Thread({ u.run() }, "stress-ul")
                ulThread.start()
                peak = sampleLoop(u, "上传", capBytes, isDownload = false, targetSec = targetSec)
                ulThread.join(3000)
                bytes = u.bytes()
                val sec = u.activeNanos / 1e9
                avg = if (sec > 0) bytes / sec else 0.0
                ul = null
            }

            finish(
                context, base, probe, ping, jitter, loss, threads,
                if (uploadDir) 0.0 else avg, if (uploadDir) 0.0 else peak,
                if (uploadDir) avg else 0.0, if (uploadDir) peak else 0.0,
                if (uploadDir) 0L else bytes, if (uploadDir) bytes else 0L,
                startedAt, cancelled = stopFlag, onDone = onDone,
                kind = TestResult.KIND_STRESS
            )
        } catch (e: Exception) {
            _state.value = _state.value.copy(
                running = false, phase = "失败",
                message = "压测失败：${e.message ?: e.javaClass.simpleName}"
            )
        } finally {
            dl = null
            ul = null
        }
    }

    /** 200ms 采样；返回本阶段峰值（每秒窗口内的瞬时速度）。 */
    private fun sampleLoop(
        test: Any,
        label: String,
        capBytes: Long,
        isDownload: Boolean,
        targetSec: Int = 0
    ): Double {
        val bytesOf: () -> Long = {
            when (test) {
                is DownloadTest -> test.bytes()
                is UploadTest -> test.bytes()
                else -> 0L
            }
        }
        val pausedOf: () -> Boolean = {
            when (test) {
                is DownloadTest -> test.paused
                is UploadTest -> test.paused
                else -> false
            }
        }
        val perThread: (Int) -> Long = { i ->
            when (test) {
                is DownloadTest -> test.perThreadBytes.get(i)
                is UploadTest -> test.perThreadBytes.get(i)
                else -> 0L
            }
        }
        val threadCount: () -> Int = {
            when (test) {
                is DownloadTest -> test.targetThreads
                is UploadTest -> test.targetThreads
                else -> 0
            }
        }
        val activeOf: () -> Int = {
            when (test) {
                is DownloadTest -> test.activeCount()
                is UploadTest -> test.activeCount()
                else -> 0
            }
        }
        val stateOf: (Int) -> Int = { i ->
            when (test) {
                is DownloadTest -> test.threadState(i)
                is UploadTest -> test.threadState(i)
                else -> 0
            }
        }
        val doneOf: () -> Boolean = {
            when (test) {
                is DownloadTest -> test.finished
                is UploadTest -> test.finished
                else -> true
            }
        }
        val segOf: (Int) -> String = { i ->
            when (test) {
                is DownloadTest -> test.threadSegment(i)
                else -> ""
            }
        }
        val activeSecOf: () -> Double = {
            when (test) {
                is DownloadTest -> test.activeNanos / 1e9
                is UploadTest -> test.activeNanos / 1e9
                else -> 0.0
            }
        }

        var prevBytes = 0L
        var prevAt = System.currentTimeMillis()
        var peak = 0.0
        var accSum = 0.0
        var accTicks = 0
        val window = ArrayDeque<Pair<Long, Long>>()   // (timeMs, bytes)
        val prevThread = LongArray(64)

        while (!stopFlag && !doneOf()) {
            Thread.sleep(200)
            val now = System.currentTimeMillis()
            val total = bytesOf()
            if (pausedOf()) {
                prevBytes = total
                prevAt = now
                continue
            }
            val dt = ((now - prevAt).coerceAtLeast(1)) / 1000.0
            val inst = ((total - prevBytes) / dt)
            prevBytes = total
            prevAt = now

            window.addLast(now to total)
            while (window.size > 5) window.removeFirst()
            val first = window.first()
            val winSec = ((now - first.first).coerceAtLeast(1)) / 1000.0
            val smooth = if (window.size > 1) (total - first.second) / winSec else inst

            if (smooth > peak) peak = smooth
            accSum += smooth
            accTicks++

            val stats = ArrayList<ThreadStat>(threadCount())
            val cnt = threadCount()
            for (i in 0 until cnt) {
                val b = perThread(i)
                val dB = (b - prevThread[i]).toDouble()
                prevThread[i] = b
                stats.add(
                    ThreadStat(
                        index = i + 1,
                        bps = dB / dt,
                        bytes = b,
                        state = stateOf(i),
                        seg = segOf(i)
                    )
                )
            }
            val act = activeOf()
            val activeSec = activeSecOf()
            val isStress = targetSec > 0
            val targetBytes = if (capBytes > 0) capBytes.toDouble() else 1.0
            val byteProg = (total / targetBytes).coerceIn(0.0, 1.0)
            val timeProg = if (isStress) (activeSec / targetSec).coerceIn(0.0, 1.0) else 0.0
            val prog = if (isStress) max(byteProg, timeProg).toFloat() else byteProg.toFloat()

            val st = _state.value
            if (isDownload) {
                _state.value = st.copy(
                    running = true,
                    phase = when {
                        pausedFlag -> "已暂停"
                        isStress -> "下载压测"
                        else -> "下载测速"
                    },
                    downBps = smooth,
                    avgDown = if (accTicks > 0) accSum / accTicks else 0.0,
                    maxDown = max(st.maxDown, peak),
                    progress = prog,
                    activeThreads = act,
                    bytes = total,
                    threadStats = stats,
                    downSamples = (st.downSamples + smooth.toFloat()).takeLast(90),
                    unit = st.unit,
                    stressElapsed = if (isStress) activeSec else st.stressElapsed
                )
            } else {
                _state.value = st.copy(
                    running = true,
                    phase = when {
                        pausedFlag -> "已暂停"
                        isStress -> "上传压测"
                        else -> "上传测速"
                    },
                    upBps = smooth,
                    maxUp = max(st.maxUp, peak),
                    avgUp = if (accTicks > 0) accSum / accTicks else 0.0,
                    progress = prog,
                    activeThreads = act,
                    bytes = total,
                    threadStats = stats,
                    upSamples = (st.upSamples + smooth.toFloat()).takeLast(90),
                    stressElapsed = if (isStress) activeSec else st.stressElapsed,
                    message = if (isStress) {
                        "$label 压测中 · ${Units.fmtBytes(total)} / ${Units.fmtBytes(capBytes)} · " +
                            "${activeSec.toInt()}s / ${targetSec}s"
                    } else {
                        "$label 中…"
                    }
                )
            }
        }
        return peak
    }

    private fun finish(
        context: Context,
        cfg: TestConfig,
        probe: ProbeInfo,
        ping: Double, jitter: Double, loss: Double,
        threads: Int,
        dlAvg: Double, dlMax: Double, ulAvg: Double, ulMax: Double,
        dlBytes: Long, ulBytes: Long,
        startedAt: Long,
        cancelled: Boolean,
        onDone: (TestResult) -> Unit,
        kind: String = TestResult.KIND_SPEED
    ) {
        val seconds = (System.currentTimeMillis() - startedAt) / 1000.0
        val result = TestResult(
            time = SimpleDateFormat("yyyy-MM-dd HH:mm:ss", Locale.getDefault()).format(Date()),
            server = probe.finalUrl,
            finalUrl = probe.finalUrl,
            dlAvg = dlAvg, dlMax = dlMax,
            ulAvg = ulAvg, ulMax = ulMax,
            ping = ping, jitter = jitter, loss = loss,
            threads = threads,
            duration = Math.round(seconds * 10) / 10.0,
            bytesDl = dlBytes, bytesUl = ulBytes,
            netType = _state.value.netType,
            rangeSupported = probe.rangeSupported,
            contentLength = probe.contentLength,
            cancelled = cancelled,
            kind = kind
        )
        if (!cancelled) {
            runCatching { HistoryDb.save(context, result) }
        }
        val isStress = kind == TestResult.KIND_STRESS
        _state.value = _state.value.copy(
            running = false,
            paused = false,
            phase = if (cancelled) "已停止" else "完成",
            downBps = 0.0,
            upBps = 0.0,
            avgDown = dlAvg,
            avgUp = ulAvg,
            maxDown = dlMax,
            maxUp = ulMax,
            progress = if (cancelled) _state.value.progress else 1f,
            threadStats = emptyList(),
            activeThreads = 0,
            result = result,
            stressElapsed = if (isStress) seconds else _state.value.stressElapsed,
            message = when {
                cancelled && isStress -> "压测已停止"
                cancelled -> "测速已停止"
                isStress -> "压测完成 · 传输 ${Units.fmtBytes(dlBytes + ulBytes)}"
                else -> "测速完成"
            }
        )
        onDone(result)
    }

    /** 启动时先探一次网络类型，界面不必等测速开始才显示 */
    fun primeNetInfo(context: Context) {
        if (_state.value.running) return
        runCatching {
            val n = NetProbe.netInfo(context)
            _state.value = _state.value.copy(netType = n.type, netDetail = n.detail)
        }
    }

    fun resetResult() {
        _state.value = _state.value.copy(result = null)
    }

    fun setUnit(unit: String) {
        _state.value = _state.value.copy(unit = unit)
    }
}