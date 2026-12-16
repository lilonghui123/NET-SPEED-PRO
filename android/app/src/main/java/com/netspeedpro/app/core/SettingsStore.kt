package com.netspeedpro.app.core

import android.content.Context
import android.content.SharedPreferences

/** 设置项持久化（与 Windows 版 config.json 字段对应）。 */
object SettingsStore {

    private const val FILE = "netspeedpro_settings"
    private const val K_URL = "speed_url"
    private const val K_DL = "download_url"
    private const val K_UL = "upload_url"
    private const val K_THREADS = "threads"
    private const val K_DURATION = "duration"
    private const val K_CAP = "cap_mb"
    private const val K_UNIT = "unit"
    private const val K_AUTO = "auto_threads"
    private const val K_THEME = "theme_mode"

    private fun sp(ctx: Context): SharedPreferences =
        ctx.applicationContext.getSharedPreferences(FILE, Context.MODE_PRIVATE)

    /** 主题模式：system（跟随系统）/ light（浅色）/ dark（深色） */
    fun themeMode(ctx: Context): String {
        val v = sp(ctx).getString(K_THEME, "system") ?: "system"
        return if (v in setOf("system", "light", "dark")) v else "system"
    }

    fun setThemeMode(ctx: Context, mode: String) {
        val v = if (mode in setOf("system", "light", "dark")) mode else "system"
        sp(ctx).edit().putString(K_THEME, v).apply()
    }

    fun load(ctx: Context): TestConfig {
        val p = sp(ctx)
        return TestConfig(
            url = p.getString(K_URL, "https://url.163.com/MN2") ?: "https://url.163.com/MN2",
            downloadUrl = p.getString(K_DL, "") ?: "",
            uploadUrl = p.getString(K_UL, "https://speed.cloudflare.com/__up")
                ?: "https://speed.cloudflare.com/__up",
            threads = p.getInt(K_THREADS, 8).coerceIn(1, 64),
            durationSec = p.getInt(K_DURATION, 10).coerceIn(3, 60),
            capMb = p.getInt(K_CAP, 200).coerceIn(20, 2048),
            unit = p.getString(K_UNIT, Units.MBPS) ?: Units.MBPS,
            autoThreads = p.getBoolean(K_AUTO, true)
        )
    }

    fun save(ctx: Context, cfg: TestConfig) {
        sp(ctx).edit()
            .putString(K_URL, cfg.url)
            .putString(K_DL, cfg.downloadUrl)
            .putString(K_UL, cfg.uploadUrl)
            .putInt(K_THREADS, cfg.threads)
            .putInt(K_DURATION, cfg.durationSec)
            .putInt(K_CAP, cfg.capMb)
            .putString(K_UNIT, cfg.unit)
            .putBoolean(K_AUTO, cfg.autoThreads)
            .apply()
    }
}