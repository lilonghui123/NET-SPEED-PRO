package com.netspeedpro.app.core

import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody
import okio.BufferedSink
import java.util.concurrent.atomic.AtomicInteger
import java.util.concurrent.atomic.AtomicLong
import java.util.concurrent.atomic.AtomicLongArray

/**
 * 多线程上传测速：使用固定长度请求体（避免长连接被服务端掐断），
 * 只统计服务器明确返回 2xx 的请求体字节，杜绝虚高。
 */
class UploadTest(
    private val endpoint: String,
    threads: Int,
    private val durationSec: Int,
    private val capBytes: Long
) {
    @Volatile var targetThreads: Int = threads.coerceIn(1, MAX_THREADS)
    @Volatile var paused: Boolean = false
    @Volatile var stopped: Boolean = false
    @Volatile var finished: Boolean = false

    private val client: OkHttpClient = NetProbe.defaultClient(MAX_THREADS)
    private val workerList = ArrayList<Thread>(MAX_THREADS)

    val perThreadBytes = AtomicLongArray(MAX_THREADS)
    private val perThreadState = IntArray(MAX_THREADS)
    private val total = AtomicLong(0)
    private val errors = AtomicInteger(0)
    private val chunkSize = AtomicInteger(512 * 1024)

    @Volatile var activeNanos: Long = 0

    private val pool: ByteArray = ByteArray(8 * 1024 * 1024).also { b ->
        val r = java.util.Random(20261205)
        r.nextBytes(b)
    }

    fun bytes(): Long = total.get()
    fun errorCount(): Int = errors.get()
    fun setThreads(n: Int) {
        targetThreads = n.coerceIn(1, MAX_THREADS)
    }

    fun threadState(i: Int): Int = synchronized(perThreadState) { perThreadState[i] }

    fun run(): Long {
        for (i in 0 until MAX_THREADS) {
            val t = Thread({ worker(i) }, "ul-worker-$i")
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
            val size = chunkSize.get().coerceIn(256 * 1024, 8 * 1024 * 1024)
            val body = object : RequestBody() {
                override fun contentType() = "application/octet-stream".toMediaType()
                override fun contentLength(): Long = size.toLong()
                override fun writeTo(sink: BufferedSink) {
                    var left = size
                    while (left > 0 && !stopped) {
                        if (paused) {
                            Thread.sleep(15)
                            continue
                        }
                        val n = minOf(left, pool.size)
                        sink.write(pool, 0, n)
                        left -= n
                    }
                }
            }
            synchronized(perThreadState) { perThreadState[index] = 1 }
            val t0 = System.nanoTime()
            try {
                val req = Request.Builder()
                    .url(endpoint)
                    .header("User-Agent", "NetSpeedPro/1.0 (Android)")
                    .post(body)
                    .build()
                client.newCall(req).execute().use { resp ->
                    resp.body?.byteStream()?.use { it.readBytes() }
                    if (resp.isSuccessful) {
                        total.addAndGet(size.toLong())
                        perThreadBytes.addAndGet(index, size.toLong())
                        val sec = (System.nanoTime() - t0) / 1e9
                        // 自适应请求体：目标单请求约 0.5 秒
                        if (sec > 0.05) {
                            when {
                                sec < 0.35 && size < 8 * 1024 * 1024 ->
                                    chunkSize.compareAndSet(size, (size * 2).coerceAtMost(8 * 1024 * 1024))
                                sec > 1.2 && size > 256 * 1024 ->
                                    chunkSize.compareAndSet(size, (size / 2).coerceAtLeast(256 * 1024))
                            }
                        }
                    } else {
                        errors.incrementAndGet()
                    }
                }
            } catch (e: Exception) {
                if (!stopped) errors.incrementAndGet()
            } finally {
                synchronized(perThreadState) { perThreadState[index] = 0 }
            }
        }
        } catch (ie: InterruptedException) {
            // 测速结束时主线程中断 worker，属正常退出路径
        } catch (t: Throwable) {
            errors.incrementAndGet()
        }
        synchronized(perThreadState) { perThreadState[index] = 2 }
    }

    fun activeCount(): Int {
        var n = 0
        synchronized(perThreadState) {
            for (i in 0 until MAX_THREADS) if (perThreadState[i] == 1) n++
        }
        return n
    }

    companion object {
        const val MAX_THREADS = 64

        /** 上传接口可用性：发 64KB 探测，要求 2xx。 */
        fun checkEndpoint(endpoint: String): Pair<Boolean, String> {
            return try {
                val c = NetProbe.defaultClient(1)
                val payload = ByteArray(64 * 1024)
                val body = object : RequestBody() {
                    override fun contentType() = "application/octet-stream".toMediaType()
                    override fun contentLength(): Long = payload.size.toLong()
                    override fun writeTo(sink: BufferedSink) {
                        sink.write(payload)
                    }
                }
                val req = Request.Builder().url(endpoint).post(body).build()
                c.newCall(req).execute().use { r ->
                    if (r.isSuccessful) true to "可用（HTTP ${r.code}）"
                    else false to "服务器返回 HTTP ${r.code}"
                }
            } catch (e: Exception) {
                false to "连接失败：${e.message ?: e.javaClass.simpleName}"
            }
        }
    }
}