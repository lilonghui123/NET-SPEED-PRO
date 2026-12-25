package com.netspeedpro.app.core

import android.content.ContentValues
import android.content.Context
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteOpenHelper

/** 本地历史记录（SQLite），字段与 Windows 版数据库保持一致。 */
object HistoryDb {

    private const val DB_NAME = "netspeedpro.db"
    private const val DB_VERSION = 2
    private const val TABLE = "results"

    private var helper: Helper? = null

    private class Helper(ctx: Context) : SQLiteOpenHelper(ctx.applicationContext, DB_NAME, null, DB_VERSION) {
        override fun onCreate(db: SQLiteDatabase) {
            db.execSQL(
                """
                CREATE TABLE $TABLE (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    time TEXT NOT NULL,
                    server TEXT,
                    final_url TEXT,
                    dl_avg REAL, dl_max REAL,
                    ul_avg REAL, ul_max REAL,
                    ping REAL, jitter REAL, loss REAL,
                    threads INTEGER, duration REAL,
                    bytes_dl INTEGER, bytes_ul INTEGER,
                    net_type TEXT, range_supported INTEGER,
                    content_length INTEGER, cancelled INTEGER,
                    kind TEXT DEFAULT 'speed'
                )
                """.trimIndent()
            )
        }

        override fun onUpgrade(db: SQLiteDatabase, oldVersion: Int, newVersion: Int) {
            // v1 → v2：新增 kind 列区分普通测速与压力测试，历史数据保留
            if (oldVersion < 2) {
                runCatching { db.execSQL("ALTER TABLE $TABLE ADD COLUMN kind TEXT DEFAULT 'speed'") }
            }
        }
    }

    private fun db(ctx: Context): SQLiteDatabase {
        val h = helper ?: Helper(ctx).also { helper = it }
        return h.writableDatabase
    }

    fun save(ctx: Context, r: TestResult) {
        val cv = ContentValues().apply {
            put("time", r.time)
            put("server", r.server)
            put("final_url", r.finalUrl)
            put("dl_avg", r.dlAvg)
            put("dl_max", r.dlMax)
            put("ul_avg", r.ulAvg)
            put("ul_max", r.ulMax)
            put("ping", r.ping)
            put("jitter", r.jitter)
            put("loss", r.loss)
            put("threads", r.threads)
            put("duration", r.duration)
            put("bytes_dl", r.bytesDl)
            put("bytes_ul", r.bytesUl)
            put("net_type", r.netType)
            put("range_supported", if (r.rangeSupported) 1 else 0)
            put("content_length", r.contentLength)
            put("cancelled", if (r.cancelled) 1 else 0)
            put("kind", r.kind)
        }
        db(ctx).insert(TABLE, null, cv)
    }

    fun list(ctx: Context, limit: Int = 100): List<TestResult> {
        val out = ArrayList<TestResult>()
        db(ctx).rawQuery(
            "SELECT time, server, final_url, dl_avg, dl_max, ul_avg, ul_max, ping, jitter, loss," +
                " threads, duration, bytes_dl, bytes_ul, net_type, range_supported, content_length, cancelled, kind" +
                " FROM $TABLE ORDER BY id DESC LIMIT ?",
            arrayOf(limit.toString())
        ).use { c ->
            while (c.moveToNext()) {
                out.add(
                    TestResult(
                        time = c.getString(0) ?: "",
                        server = c.getString(1) ?: "",
                        finalUrl = c.getString(2) ?: "",
                        dlAvg = c.getDouble(3),
                        dlMax = c.getDouble(4),
                        ulAvg = c.getDouble(5),
                        ulMax = c.getDouble(6),
                        ping = c.getDouble(7),
                        jitter = c.getDouble(8),
                        loss = c.getDouble(9),
                        threads = c.getInt(10),
                        duration = c.getDouble(11),
                        bytesDl = c.getLong(12),
                        bytesUl = c.getLong(13),
                        netType = c.getString(14) ?: "",
                        rangeSupported = c.getInt(15) == 1,
                        contentLength = c.getLong(16),
                        cancelled = c.getInt(17) == 1,
                        kind = c.getString(18) ?: TestResult.KIND_SPEED
                    )
                )
            }
        }
        return out
    }

    fun clear(ctx: Context) {
        db(ctx).delete(TABLE, null, null)
    }

    fun count(ctx: Context): Int {
        db(ctx).rawQuery("SELECT COUNT(*) FROM $TABLE", null).use { c ->
            return if (c.moveToFirst()) c.getInt(0) else 0
        }
    }

    /** 导出 CSV（用于分享/报告中转） */
    fun toCsv(rows: List<TestResult>): String {
        val sb = StringBuilder()
        sb.append("时间,类型,服务器,平均下载Mbps,最大下载Mbps,平均上传Mbps,最大上传Mbps,Ping(ms),抖动(ms),丢包(%),线程,耗时(s),下载量MB,上传量MB,网络类型\n")
        for (r in rows) {
            sb.append(
                listOf(
                    r.time,
                    if (r.kind == TestResult.KIND_STRESS) "压力测试" else "普通测速",
                    r.server,
                    fmt(r.dlAvg * 8 / 1e6), fmt(r.dlMax * 8 / 1e6),
                    fmt(r.ulAvg * 8 / 1e6), fmt(r.ulMax * 8 / 1e6),
                    fmt(r.ping), fmt(r.jitter), fmt(r.loss),
                    r.threads.toString(), fmt(r.duration),
                    fmt(r.bytesDl / 1048576.0), fmt(r.bytesUl / 1048576.0),
                    r.netType
                ).joinToString(",")
            ).append('\n')
        }
        return sb.toString()
    }

    private fun fmt(v: Double): String = String.format("%.2f", v)
}