package com.netspeedpro.app.core

import okhttp3.OkHttpClient
import okhttp3.Request
import java.util.concurrent.atomic.AtomicInteger
import java.util.concurrent.atomic.AtomicLong
import java.util.concurrent.atomic.AtomicLongArray
import kotlin.math.min

/**
 * 多线程分段下载测速：真实 HTTP Range 传输，按实际读到的字节累计。
 * 分段采用抢占式分配，快线程自动领下一段（与 Windows 版算法一致）。
 */
class DownloadTest(
    private val url: String,
    private val contentLength: Long,
    threads: Int,
    private val durationSec: Int,
    private val capBytes: Long,
    /** 压测用：游标走到文件末尾后回绕到 0，可喂满超出源文件体积的目标数据量 */
    private val loopOnEnd: Boolean = false
) {
    @Volatile var targetThreads: Int = threads.coerceIn(1, MAX_THREADS)
    @Volatile var paused: Boolean = false
    @Volatile var stopped: Boolean = false
    @Volatile var finished: Boolean = false

    private val client: OkHttpClient = NetProbe.defaultClient(MAX_THREADS)
    private val workerList = ArrayList<Thread>(MAX_THREADS)

    val perThreadBytes = AtomicLongArray(MAX_THREADS)
    private val perThreadState = IntArray(MAX_THREADS)
    private val perThreadSeg = arrayOfNulls<String>(MAX_THREADS)

    private val total = AtomicLong(0)
    private val segmentCursor = AtomicLong(0)
    private val errors = AtomicInteger(0)
    private val segmentCount = AtomicInteger(0)

    /** 有效计时（暂停不计入），单位纳秒 */
    @Volatile var activeNanos: Long = 0

    private var segSize: Long = 8L * 1024 * 1024

    fun bytes(): Long = total.get()
    fun errorCount(): Int = errors.get()
    fun segments(): Int = segmentCount.get()

    fun threadState(i: Int): Int = synchronized(perThreadState) { perThreadState[i] }
    fun threadSegment(i: Int): String = synchronized(perThreadSeg) { perThreadSeg[i] ?: "" }

    fun setThreads(n: Int) {
        targetThreads = n.coerceIn(1, MAX_THREADS)
    }

    fun run(): Long {
        // 分段大小：目标让每线程约 6 个分段，512KB - 8MB
        val targetBytes = capBytes.coerceAtLeast(64L * 1024 * 1024)
        segSize = min(8L * 1024 * 1024, (targetBytes / (targetThreads * 6L)).coerceAtLeast(512L * 1024))
        // 随机起点，避免命中缓存造成虚假高速
        val span = (contentLength - segSize * 4).coerceAtLeast(1)
        segmentCursor.set((Math.random() * span).toLong() / 4096 * 4096)

        for (i in 0 until MAX_THREADS) {
            val t = Thread({ worker(i) }, "dl-worker-$i")
            t.isDaemon = true
            t.start()
            workerList.add(t)
        }

        val startAt = System.nanoTime()
        var last = startAt
        while (true) {
            Thread.sleep(50)
            val now = System.nanoTime()
            if (!paused) activeNanos += (now - last)
            last = now
            if (stopped) break
            if (total.get() >= capBytes) break
            if (activeNanos / 1_000_000_000.0 >= durationSec) break
        }
        stopped = true
        workerList.forEach { it.interrupt() }
        workerList.forEach { runCatching { it.join(1500) } }
        runCatching { client.dispatcher.executorService.shutdown() }
        runCatching { client.connectionPool.evictAll() }
        finished = true
        return total.get()
    }

    private fun worker(index: Int) {
        val buf = ByteArray(128 * 1024)
        try {
        while (!stopped) {
            if (index >= targetThreads) {
                synchronized(perThreadState) { perThreadState[index] = 0 }
                Thread.sleep(20)
                continue
            }
            if (paused) {
                Thread.sleep(30)
                continue
            }
            val start = nextStart()
            if (start < 0) {
                synchronized(perThreadState) { perThreadState[index] = 2 }
                Thread.sleep(50)
                continue
            }
            val end = min(start + segSize - 1, contentLength - 1)
            synchronized(perThreadState) {
                perThreadState[index] = 1
                perThreadSeg[index] = "${start / 1048576}-${end / 1048576}MB"
            }
            segmentCount.incrementAndGet()
            var got = 0L
            try {
                val req = Request.Builder()
                    .url(url)
                    .header("Range", "bytes=$start-$end")
                    .header("User-Agent", "NetSpeedPro/1.0 (Android)")
                    .build()
                client.newCall(req).execute().use { resp ->
                    if (resp.code != 206) {
                        errors.incrementAndGet()
                    } else {
                        val stream = resp.body?.byteStream()
                        if (stream != null) {
                            while (!stopped) {
                                if (paused) {
                                    Thread.sleep(20)
                                    continue
                                }
                                if (index >= targetThreads) break
                                val n = stream.read(buf)
                                if (n <= 0) break
                                got += n
                                total.addAndGet(n.toLong())
                                perThreadBytes.addAndGet(index, n.toLong())
                            }
                        }
                    }
                }
            } catch (e: Exception) {
                if (!stopped) errors.incrementAndGet()
            } finally {
                synchronized(perThreadState) { perThreadState[index] = 0 }
            }
            if (got == 0L && stopped) break
        }
        } catch (ie: InterruptedException) {
            // 测速结束时主线程会中断 worker，属正常退出路径
        } catch (t: Throwable) {
            errors.incrementAndGet()
        }
        synchronized(perThreadState) { perThreadState[index] = 2 }
    }

    /**
     * 抢占式分配下一段起点。返回 -1 表示没有可用分段。
     * loopOnEnd=true 时游标超出文件末尾会自动回绕，供长时间压测重复读取同一文件。
     */
    private fun nextStart(): Long {
        if (contentLength <= 0) return -1
        while (true) {
            val cur = segmentCursor.get()
            if (cur >= contentLength) {
                if (!loopOnEnd) return -1
                if (segmentCursor.compareAndSet(cur, 0)) continue
                continue
            }
            if (segmentCursor.compareAndSet(cur, cur + segSize)) return cur
        }
    }

    /** 当前活跃线程数（有实际吞吐的线程） */
    fun activeCount(): Int {
        var n = 0
        synchronized(perThreadState) {
            for (i in 0 until MAX_THREADS) if (perThreadState[i] == 1) n++
        }
        return n
    }

    companion object {
        const val MAX_THREADS = 64
    }
}