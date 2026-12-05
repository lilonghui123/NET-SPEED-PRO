import Foundation
import SQLite3

/// 测速结果（三端字段统一）
struct TestResult: Identifiable, Codable, Equatable {
    var id: Int64 = 0
    var time: String
    var server: String
    var finalURL: String
    var dlAvg: Double
    var dlMax: Double
    var ulAvg: Double
    var ulMax: Double
    var ping: Double
    var jitter: Double
    var loss: Double
    var threads: Int
    var duration: Double
    var bytesDl: Int64
    var bytesUl: Int64
    var netType: String
    var rangeSupported: Bool
    var contentLength: Int64
    var cancelled: Bool
}

/// 本地历史记录（SQLite，表结构与 Android 版一致）
final class HistoryStore {
    static let shared = HistoryStore()

    private var db: OpaquePointer?
    private let lock = NSLock()

    private init() {
        let fm = FileManager.default
        guard let dir = fm.urls(for: .applicationSupportDirectory, in: .userDomainMask).first else { return }
        try? fm.createDirectory(at: dir, withIntermediateDirectories: true)
        let path = dir.appendingPathComponent("netspeedpro.db").path
        if sqlite3_open(path, &db) != SQLITE_OK {
            db = nil
            return
        }
        let sql = """
        CREATE TABLE IF NOT EXISTS results (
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
            content_length INTEGER, cancelled INTEGER
        );
        """
        sqlite3_exec(db, sql, nil, nil, nil)
    }

    func save(_ r: TestResult) {
        lock.lock(); defer { lock.unlock() }
        guard let db = db else { return }
        let sql = """
        INSERT INTO results (time, server, final_url, dl_avg, dl_max, ul_avg, ul_max, ping, jitter, loss,
        threads, duration, bytes_dl, bytes_ul, net_type, range_supported, content_length, cancelled)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?);
        """
        var stmt: OpaquePointer?
        guard sqlite3_prepare_v2(db, sql, -1, &stmt, nil) == SQLITE_OK else { return }
        defer { sqlite3_finalize(stmt) }

        sqlite3_bind_text(stmt, 1, (r.time as NSString).utf8String, -1, nil)
        sqlite3_bind_text(stmt, 2, (r.server as NSString).utf8String, -1, nil)
        sqlite3_bind_text(stmt, 3, (r.finalURL as NSString).utf8String, -1, nil)
        sqlite3_bind_double(stmt, 4, r.dlAvg)
        sqlite3_bind_double(stmt, 5, r.dlMax)
        sqlite3_bind_double(stmt, 6, r.ulAvg)
        sqlite3_bind_double(stmt, 7, r.ulMax)
        sqlite3_bind_double(stmt, 8, r.ping)
        sqlite3_bind_double(stmt, 9, r.jitter)
        sqlite3_bind_double(stmt, 10, r.loss)
        sqlite3_bind_int(stmt, 11, Int32(r.threads))
        sqlite3_bind_double(stmt, 12, r.duration)
        sqlite3_bind_int64(stmt, 13, r.bytesDl)
        sqlite3_bind_int64(stmt, 14, r.bytesUl)
        sqlite3_bind_text(stmt, 15, (r.netType as NSString).utf8String, -1, nil)
        sqlite3_bind_int(stmt, 16, r.rangeSupported ? 1 : 0)
        sqlite3_bind_int64(stmt, 17, r.contentLength)
        sqlite3_bind_int(stmt, 18, r.cancelled ? 1 : 0)
        sqlite3_step(stmt)
    }

    func list(limit: Int = 200) -> [TestResult] {
        lock.lock(); defer { lock.unlock() }
        guard let db = db else { return [] }
        let sql = """
        SELECT id, time, server, final_url, dl_avg, dl_max, ul_avg, ul_max, ping, jitter, loss,
        threads, duration, bytes_dl, bytes_ul, net_type, range_supported, content_length, cancelled
        FROM results ORDER BY id DESC LIMIT ?;
        """
        var stmt: OpaquePointer?
        var out: [TestResult] = []
        guard sqlite3_prepare_v2(db, sql, -1, &stmt, nil) == SQLITE_OK else { return out }
        defer { sqlite3_finalize(stmt) }
        sqlite3_bind_int(stmt, 1, Int32(limit))
        while sqlite3_step(stmt) == SQLITE_ROW {
            func text(_ i: Int32) -> String {
                guard let c = sqlite3_column_text(stmt, i) else { return "" }
                return String(cString: c)
            }
            out.append(TestResult(
                id: sqlite3_column_int64(stmt, 0),
                time: text(1),
                server: text(2),
                finalURL: text(3),
                dlAvg: sqlite3_column_double(stmt, 4),
                dlMax: sqlite3_column_double(stmt, 5),
                ulAvg: sqlite3_column_double(stmt, 6),
                ulMax: sqlite3_column_double(stmt, 7),
                ping: sqlite3_column_double(stmt, 8),
                jitter: sqlite3_column_double(stmt, 9),
                loss: sqlite3_column_double(stmt, 10),
                threads: Int(sqlite3_column_int(stmt, 11)),
                duration: sqlite3_column_double(stmt, 12),
                bytesDl: sqlite3_column_int64(stmt, 13),
                bytesUl: sqlite3_column_int64(stmt, 14),
                netType: text(15),
                rangeSupported: sqlite3_column_int(stmt, 16) == 1,
                contentLength: sqlite3_column_int64(stmt, 17),
                cancelled: sqlite3_column_int(stmt, 18) == 1
            ))
        }
        return out
    }

    func clear() {
        lock.lock(); defer { lock.unlock() }
        guard let db = db else { return }
        sqlite3_exec(db, "DELETE FROM results;", nil, nil, nil)
    }

    func csv(_ rows: [TestResult]) -> String {
        var s = "时间,服务器,平均下载Mbps,最大下载Mbps,平均上传Mbps,最大上传Mbps,Ping(ms),抖动(ms),丢包(%),线程,耗时(s),下载量MB,上传量MB,网络类型\n"
        for r in rows {
            let line = [
                r.time, r.server,
                String(format: "%.2f", r.dlAvg * 8 / 1e6),
                String(format: "%.2f", r.dlMax * 8 / 1e6),
                String(format: "%.2f", r.ulAvg * 8 / 1e6),
                String(format: "%.2f", r.ulMax * 8 / 1e6),
                String(format: "%.2f", r.ping),
                String(format: "%.2f", r.jitter),
                String(format: "%.2f", r.loss),
                "\(r.threads)",
                String(format: "%.1f", r.duration),
                String(format: "%.2f", Double(r.bytesDl) / 1_048_576.0),
                String(format: "%.2f", Double(r.bytesUl) / 1_048_576.0),
                r.netType
            ].joined(separator: ",")
            s += line + "\n"
        }
        return s
    }

    /// 生成可分享的 HTML 测速报告
    func htmlReport(_ rows: [TestResult]) -> String {
        var body = ""
        for r in rows {
            body += """
            <tr><td>\(r.time)</td>
            <td>\(String(format: "%.2f", r.dlAvg * 8 / 1e6))</td>
            <td>\(String(format: "%.2f", r.ulAvg * 8 / 1e6))</td>
            <td>\(String(format: "%.0f", r.ping))</td>
            <td>\(String(format: "%.1f", r.jitter))</td>
            <td>\(String(format: "%.1f", r.loss))</td>
            <td>\(r.threads)</td>
            <td>\(String(format: "%.1f", r.duration))</td></tr>
            """
        }
        return """
        <!doctype html><html><head><meta charset="utf-8">
        <title>NET SPEED PRO 测速报告</title>
        <style>body{background:#060a12;color:#dce7f5;font-family:-apple-system,sans-serif;padding:24px}
        table{border-collapse:collapse;width:100%}th,td{border:1px solid #1b2a44;padding:8px;font-size:13px;text-align:center}
        th{background:#101b2e;color:#00e5ff}h1{font-size:20px}</style></head>
        <body><h1>NET SPEED PRO 测速报告</h1>
        <p>记录数：\(rows.count)　单位：Mbps / ms / %</p>
        <table><tr><th>时间</th><th>下载 Mbps</th><th>上传 Mbps</th><th>Ping</th><th>抖动</th><th>丢包</th><th>线程</th><th>耗时 s</th></tr>
        \(body)</table></body></html>
        """
    }
}