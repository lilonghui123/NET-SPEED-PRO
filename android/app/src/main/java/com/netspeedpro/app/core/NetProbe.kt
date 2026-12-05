package com.netspeedpro.app.core

import android.content.Context
import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import okhttp3.OkHttpClient
import okhttp3.Request
import java.net.InetSocketAddress
import java.net.Socket
import java.util.concurrent.TimeUnit
import kotlin.math.abs

data class NetInfo(
    val type: String = "未知",
    val detail: String = "",
    val ip: String = "",
    val linkMbps: Int = 0
)

data class ProbeInfo(
    val ok: Boolean = false,
    val message: String = "",
    val finalUrl: String = "",
    val contentLength: Long = 0L,
    val rangeSupported: Boolean = false,
    val contentType: String = "",
    val handshakeMs: Double = 0.0,
    val redirects: Int = 0
)

object NetProbe {

    fun defaultClient(threads: Int = 8): OkHttpClient = OkHttpClient.Builder()
        .connectTimeout(8, TimeUnit.SECONDS)
        .readTimeout(20, TimeUnit.SECONDS)
        .writeTimeout(20, TimeUnit.SECONDS)
        .retryOnConnectionFailure(true)
        .dispatcher(okhttp3.Dispatcher().apply {
            maxRequests = (threads * 2).coerceAtLeast(16)
            maxRequestsPerHost = (threads * 2).coerceAtLeast(16)
        })
        .build()

    /** 解析重定向 + 检测 Range 支持；只在文件确实可分片时才认为可做多线程测速。 */
    fun probe(client: OkHttpClient, url: String): ProbeInfo {
        var redirects = 0
        try {
            // 先取 1 字节，观察状态码与 Content-Range
            var current = url
            var response = runCatching {
                val req = Request.Builder().url(current)
                    .header("Range", "bytes=0-0")
                    .header("User-Agent", "NetSpeedPro/1.0 (Android)")
                    .build()
                client.newCall(req).execute()
            }.getOrElse { e ->
                return ProbeInfo(false, "连接失败：${e.message ?: e.javaClass.simpleName}")
            }

            val t0 = System.nanoTime()
            response.use { r ->
                var chain = 0
                var pr = r.priorResponse
                while (pr != null) {
                    chain++
                    pr = pr.priorResponse
                }
                redirects = chain
                current = r.request.url.toString()
                val code = r.code
                val acceptRanges = r.header("Accept-Ranges")
                val contentRange = r.header("Content-Range")
                val len = r.header("Content-Length")?.toLongOrNull() ?: 0L
                val total = contentRange?.substringAfter("/")?.toLongOrNull() ?: len
                val type = r.header("Content-Type") ?: ""
                val rangeOk = code == 206 && contentRange != null

                if (code !in 200..299) {
                    return ProbeInfo(
                        false,
                        "服务器返回 HTTP $code，无法作为测速资源",
                        current, total, false, type
                    )
                }
                val handshake = (System.nanoTime() - t0) / 1_000_000.0
                if (!rangeOk) {
                    return ProbeInfo(
                        false,
                        "该资源不支持分段下载（Accept-Ranges=$acceptRanges），" +
                            "请在设置中改用支持 Range 的大文件直链",
                        current, total, false, type, handshake, redirects
                    )
                }
                if (total < 20L * 1024 * 1024) {
                    return ProbeInfo(
                        false,
                        "资源仅 ${Units.fmtBytes(total)}，太小不足以测速",
                        current, total, true, type, handshake, redirects
                    )
                }
                return ProbeInfo(true, "可用", current, total, true, type, handshake, redirects)
            }
        } catch (e: Exception) {
            return ProbeInfo(false, "探测异常：${e.message ?: e.javaClass.simpleName}")
        }
    }

    /** TCP 建连延迟：10 次采样，输出 ping / jitter / loss。 */
    fun latency(host: String, port: Int, count: Int = 10): Triple<Double, Double, Double> {
        val samples = ArrayList<Double>(count)
        var fail = 0
        repeat(count) {
            try {
                val t0 = System.nanoTime()
                Socket().use { s ->
                    s.connect(InetSocketAddress(host, port), 3000)
                }
                samples.add((System.nanoTime() - t0) / 1_000_000.0)
            } catch (e: Exception) {
                fail++
            }
            Thread.sleep(60)
        }
        if (samples.isEmpty()) return Triple(0.0, 0.0, 100.0)
        val ping = samples.average()
        var jitter = 0.0
        for (i in 1 until samples.size) jitter += abs(samples[i] - samples[i - 1])
        jitter = if (samples.size > 1) jitter / (samples.size - 1) else 0.0
        val loss = fail * 100.0 / count
        return Triple(round1(ping), round1(jitter), round1(loss))
    }

    fun hostPort(url: String): Pair<String, Int> {
        return try {
            val u = java.net.URI(url)
            val host = u.host ?: ""
            val port = if (u.port > 0) u.port else if (u.scheme == "https") 443 else 80
            host to port
        } catch (e: Exception) {
            "" to 443
        }
    }

    /** 当前网络类型与连接信息（WiFi / 移动数据 / 以太网）。 */
    fun netInfo(context: Context): NetInfo {
        return try {
            val cm = context.getSystemService(Context.CONNECTIVITY_SERVICE) as ConnectivityManager
            val n = cm.activeNetwork ?: return NetInfo("离线", "无可用网络")
            val cap = cm.getNetworkCapabilities(n) ?: return NetInfo("未知", "")
            val lp = cm.getLinkProperties(n)
            val ip = lp?.linkAddresses?.firstOrNull { !it.address.isLoopbackAddress }?.address?.hostAddress ?: ""
            when {
                cap.hasTransport(NetworkCapabilities.TRANSPORT_WIFI) -> {
                    val mbps = cap.linkDownstreamBandwidthKbps / 1000
                    NetInfo("WiFi", "无线局域网", ip, mbps)
                }
                cap.hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR) -> {
                    val mbps = cap.linkDownstreamBandwidthKbps / 1000
                    NetInfo("移动数据", cellularGen(cap), ip, mbps)
                }
                cap.hasTransport(NetworkCapabilities.TRANSPORT_ETHERNET) -> NetInfo("以太网", "有线连接", ip, 0)
                else -> NetInfo("其他", "", ip, 0)
            }
        } catch (e: Exception) {
            NetInfo("未知", "")
        }
    }

    private fun cellularGen(cap: NetworkCapabilities): String = when {
        cap.hasCapability(NetworkCapabilities.NET_CAPABILITY_TEMPORARILY_NOT_METERED) -> "移动数据（不限量）"
        else -> "蜂窝网络"
    }

    fun round1(v: Double): Double = Math.round(v * 10.0) / 10.0
}