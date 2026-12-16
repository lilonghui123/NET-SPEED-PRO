"""NET SPEED PRO - Excel 导出与 HTML 测速报告"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from .units import fmt_bytes, fmt_speed, bps_to

# openpyxl 只在真正导出 Excel 时才需要（import 一次约 0.3–0.5 秒），
# 放到函数内部做延迟导入，避免拖慢程序启动。


def export_excel(rows: List[Dict[str, Any]], path: Path, unit: str = "Mbps") -> Path:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    wb = Workbook()
    ws = wb.active
    ws.title = "测速历史"
    title_font = Font(name="微软雅黑", size=14, bold=True, color="FFFFFF")
    head_font = Font(name="微软雅黑", size=10, bold=True, color="FFFFFF")
    body_font = Font(name="微软雅黑", size=10, color="1F2430")
    head_fill = PatternFill("solid", fgColor="1B4B7A")
    title_fill = PatternFill("solid", fgColor="0B1220")
    alt_fill = PatternFill("solid", fgColor="EAF3FB")
    thin = Side(style="thin", color="B9C7D6")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    headers = ["序号", "测试时间", "测速服务器", "最终地址", f"平均下载({unit})",
               f"最大下载({unit})", f"平均上传({unit})", f"最大上传({unit})",
               "Ping(ms)", "抖动(ms)", "丢包(%)", "线程数", "下载数据量", "上传数据量", "耗时(s)", "备注"]
    widths = [6, 20, 34, 46, 16, 16, 16, 16, 10, 10, 9, 8, 13, 13, 9, 48]

    ncol = len(headers)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncol)
    c = ws.cell(row=1, column=1, value="NET SPEED PRO  V1.0  ·  网络测速历史报表")
    c.font = title_font
    c.fill = title_fill
    c.alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[1].height = 30
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=ncol)
    c2 = ws.cell(row=2, column=1,
                 value=f"导出时间：{time.strftime('%Y-%m-%d %H:%M:%S')}    记录数：{len(rows)}    "
                       f"速度单位：{unit}    （1 MB/s = 8 Mbps）")
    c2.font = Font(name="微软雅黑", size=9, color="5A6A80")
    ws.row_dimensions[2].height = 22

    for j, h in enumerate(headers, start=1):
        cell = ws.cell(row=3, column=j, value=h)
        cell.font = head_font
        cell.fill = head_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border
        ws.column_dimensions[get_column_letter(j)].width = widths[j - 1]
    ws.row_dimensions[3].height = 30

    for i, r in enumerate(rows, start=1):
        try:
            notes = json.loads(r.get("notes") or "[]")
        except Exception:  # noqa: BLE001
            notes = []
        vals = [i, r.get("test_time", ""), r.get("server", ""), r.get("final_url", ""),
                round(bps_to(r.get("dl_avg") or 0, unit), 2),
                round(bps_to(r.get("dl_max") or 0, unit), 2),
                round(bps_to(r.get("ul_avg") or 0, unit), 2),
                round(bps_to(r.get("ul_max") or 0, unit), 2),
                round(r.get("ping") or 0, 1), round(r.get("jitter") or 0, 1),
                round(r.get("loss") or 0, 1), r.get("threads") or 0,
                fmt_bytes(r.get("bytes_dl") or 0), fmt_bytes(r.get("bytes_ul") or 0),
                round(r.get("duration") or 0, 1), "；".join(notes)]
        row_i = i + 3
        for j, v in enumerate(vals, start=1):
            cell = ws.cell(row=row_i, column=j, value=v)
            cell.font = body_font
            cell.border = border
            cell.alignment = Alignment(horizontal="center" if j not in (3, 4, 16) else "left",
                                       vertical="center")
            if i % 2 == 0:
                cell.fill = alt_fill
        ws.row_dimensions[row_i].height = 20

    ws.freeze_panes = "A4"
    ws.auto_filter.ref = f"A3:{get_column_letter(ncol)}{max(3, len(rows) + 3)}"

    # 汇总页
    ws2 = wb.create_sheet("汇总")
    ws2.column_dimensions["A"].width = 24
    ws2.column_dimensions["B"].width = 22
    ws2["A1"] = "NET SPEED PRO 测速汇总"
    ws2["A1"].font = Font(name="微软雅黑", size=13, bold=True, color="1B4B7A")
    if rows:
        dl_avgs = [r["dl_avg"] for r in rows if r.get("dl_avg")]
        dl_maxs = [r["dl_max"] for r in rows if r.get("dl_max")]
        ul_avgs = [r["ul_avg"] for r in rows if r.get("ul_avg")]
        ul_maxs = [r["ul_max"] for r in rows if r.get("ul_max")]
        pings = [r["ping"] for r in rows if r.get("ping")]
        jit = [r["jitter"] for r in rows if r.get("jitter")]
        loss = [r["loss"] for r in rows if r.get("loss") is not None]
        items = [
            ("记录数", len(rows)),
            (f"平均下载 ({unit})", round(sum(dl_avgs) / len(dl_avgs), 2) if dl_avgs else "-"),
            (f"最高下载 ({unit})", round(max(dl_maxs), 2) if dl_maxs else "-"),
            (f"平均上传 ({unit})", round(sum(ul_avgs) / len(ul_avgs), 2) if ul_avgs else "-"),
            (f"最高上传 ({unit})", round(max(ul_maxs), 2) if ul_maxs else "-"),
            ("最低 Ping (ms)", round(min(pings), 1) if pings else "-"),
            ("平均抖动 (ms)", round(sum(jit) / len(jit), 1) if jit else "-"),
            ("平均丢包 (%)", round(sum(loss) / len(loss), 1) if loss else "-"),
        ]
        for i, (k, v) in enumerate(items, start=3):
            ws2.cell(row=i, column=1, value=k).font = Font(name="微软雅黑", size=10, bold=True)
            ws2.cell(row=i, column=2, value=v).font = Font(name="微软雅黑", size=10)
            ws2.cell(row=i, column=1).fill = PatternFill("solid", fgColor="EAF3FB")
            ws2.cell(row=i, column=1).border = border
            ws2.cell(row=i, column=2).border = border

    wb.save(path)
    return path


def build_html_report(result: Dict[str, Any], env: Dict[str, Any], unit: str = "Mbps",
                      path: Optional[Path] = None) -> Path:
    if path is None:
        path = Path.home() / "Desktop" / f"NET_SPEED_PRO_报告_{time.strftime('%Y%m%d_%H%M%S')}.html"
    path.parent.mkdir(parents=True, exist_ok=True)

    def sp(key):
        return fmt_speed(result.get(key) or 0, unit)

    rows = [
        ("平均下载速度", f"{sp('dl_avg')} {unit}"),
        ("最大下载速度", f"{sp('dl_max')} {unit}"),
        ("平均上传速度", f"{sp('ul_avg')} {unit}" if result.get("ul_avg") else "未测试"),
        ("最大上传速度", f"{sp('ul_max')} {unit}" if result.get("ul_max") else "未测试"),
        ("网络延迟 Ping", f"{result.get('ping', 0):.1f} ms"),
        ("网络抖动 Jitter", f"{result.get('jitter', 0):.1f} ms"),
        ("丢包率", f"{result.get('loss', 0):.1f} %"),
        ("使用线程", f"{result.get('threads', 0)} 线程"),
        ("测速服务器", result.get("final_url", "") or result.get("server", "")),
        ("测试时间", result.get("test_time", "")),
        ("测试总耗时", f"{result.get('duration', 0):.1f} s"),
        ("下载数据量", fmt_bytes(result.get("bytes_dl", 0))),
        ("上传数据量", fmt_bytes(result.get("bytes_ul", 0))),
    ]
    trs = "".join(
        f"<tr><td class='k'>{k}</td><td class='v'>{v}</td></tr>" for k, v in rows)
    notes = "".join(f"<li>{n}</li>" for n in (result.get("notes") or [])) or "<li>无异常，测试过程正常</li>"
    rounds = ""
    for r in result.get("rounds", []):
        rounds += (f"<tr><td>{r['phase']}</td><td>{r['index']}</td><td>{fmt_speed(r['avg'], unit)}</td>"
                   f"<td>{fmt_speed(r['max'], unit)}</td><td>{fmt_bytes(r['bytes'])}</td>"
                   f"<td>{r['duration']:.1f}s</td></tr>")
    if not rounds:
        rounds = "<tr><td colspan='6'>无分轮数据</td></tr>"

    html = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>NET SPEED PRO 测速报告</title>
<style>
 body{{margin:0;background:#070B14;color:#DCE7F5;font-family:"Microsoft YaHei",Segoe UI,sans-serif;padding:40px}}
 .card{{max-width:960px;margin:0 auto;background:linear-gradient(160deg,#0E1A2E,#0A1322);
 border:1px solid #1C3350;border-radius:18px;padding:36px;box-shadow:0 24px 60px rgba(0,229,255,.08)}}
 h1{{margin:0 0 6px;font-size:26px;letter-spacing:3px;color:#00E5FF}}
 .sub{{color:#6B7A90;font-size:13px;margin-bottom:26px}}
 .hero{{display:flex;gap:26px;flex-wrap:wrap;margin-bottom:26px}}
 .big{{flex:1;min-width:220px;background:rgba(0,229,255,.06);border:1px solid #17405E;border-radius:14px;padding:20px}}
 .big .lbl{{font-size:12px;color:#6B7A90;letter-spacing:1px}}
 .big .num{{font-size:44px;font-weight:700;color:#00E5FF;line-height:1.1}}
 .big .un{{font-size:13px;color:#7FA6C8;margin-left:6px}}
 .big.up{{background:rgba(45,123,255,.08);border-color:#1B3A6B}}
 .big.up .num{{color:#5B9BFF}}
 table{{width:100%;border-collapse:collapse;font-size:13px}}
 td{{padding:9px 12px;border-bottom:1px solid #14263C}}
 td.k{{color:#8FA6BD;width:180px}}
 td.v{{color:#EAF4FF}}
 h3{{color:#7FA6C8;font-size:14px;margin:26px 0 8px;letter-spacing:1px}}
 ul{{color:#9FB4C8;font-size:13px;line-height:1.9;padding-left:20px}}
 .foot{{margin-top:26px;color:#4C5A6C;font-size:12px}}
 th{{text-align:left;padding:8px 12px;color:#8FA6BD;font-weight:500;background:#0D1A2B}}
</style></head><body><div class="card">
<h1>NET SPEED PRO V1.0 测速报告</h1>
<div class="sub">主机 {env.get('hostname','')} · {env.get('primary_adapter','')} · 内网 {env.get('local_ip','')} · 网关 {env.get('gateway','')}</div>
<div class="hero">
 <div class="big"><div class="lbl">平均下载速度</div><div class="num">{sp('dl_avg')}<span class="un">{unit}</span></div></div>
 <div class="big"><div class="lbl">最大下载速度</div><div class="num">{sp('dl_max')}<span class="un">{unit}</span></div></div>
 <div class="big up"><div class="lbl">平均上传速度</div><div class="num">{sp('ul_avg')}<span class="un">{unit}</span></div></div>
</div>
<h3>测试详情</h3>
<table>{trs}</table>
<h3>分轮明细</h3>
<table><tr><th>阶段</th><th>轮次</th><th>平均速度({unit})</th><th>峰值速度({unit})</th><th>数据量</th><th>耗时</th></tr>{rounds}</table>
<h3>提示与备注</h3><ul>{notes}</ul>
<div class="foot">由 NET SPEED PRO V1.0 生成 · 数据来自真实 HTTP 传输字节统计 · {time.strftime('%Y-%m-%d %H:%M:%S')}</div>
</div></body></html>"""
    path.write_text(html, encoding="utf-8")
    return path