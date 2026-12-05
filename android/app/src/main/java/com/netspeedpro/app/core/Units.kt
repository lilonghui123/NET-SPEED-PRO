package com.netspeedpro.app.core

/** 与 Windows 版完全一致的单位换算与格式化口径。 */
object Units {

    const val MBPS = "Mbps"
    const val MBs = "MB/s"
    const val KBs = "KB/s"

    /** bps（字节/秒）转显示值 */
    fun fromBps(bps: Double, unit: String): Double = when (unit) {
        MBPS -> bps * 8.0 / 1_000_000.0
        MBs -> bps / 1_048_576.0
        else -> bps / 1024.0
    }

    fun fmtSpeed(bps: Double, unit: String): String {
        val v = fromBps(bps, unit)
        return when {
            v >= 1000 -> String.format("%.1f", v)
            v >= 100 -> String.format("%.1f", v)
            else -> String.format("%.2f", v)
        }
    }

    fun speedText(bps: Double, unit: String): String = fmtSpeed(bps, unit) + " " + unit

    fun fmtBytes(bytes: Long): String {
        if (bytes < 1024) return "$bytes B"
        val kb = bytes / 1024.0
        if (kb < 1024) return String.format("%.1f KB", kb)
        val mb = kb / 1024.0
        if (mb < 1024) return String.format("%.1f MB", mb)
        return String.format("%.2f GB", mb / 1024.0)
    }

    /** 由字节数与有效秒数计算 bps */
    fun bpsOf(bytes: Long, seconds: Double): Double {
        if (seconds <= 0.0) return 0.0
        return bytes.toDouble() / seconds
    }
}