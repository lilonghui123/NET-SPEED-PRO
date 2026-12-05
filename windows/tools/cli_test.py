"""命令行测速验证工具：用真实网络流量验证引擎与统计口径。

用法：
    python tools/cli_test.py [线程数] [时长秒] [数据量MB] [网址]
"""
from __future__ import annotations

import asyncio
import os
import sys
import time

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "src"))

from core.config import Config  # noqa: E402
from core.downloader import measure_download_round  # noqa: E402
from core.probe import (default_session, host_port, measure_latency,  # noqa: E402
                        probe_url)
from core.uploader import UploadTest, check_upload_endpoint  # noqa: E402


async def main():
    threads = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    duration = float(sys.argv[2]) if len(sys.argv) > 2 else 10
    cap_mb = int(sys.argv[3]) if len(sys.argv) > 3 else 200
    url = sys.argv[4] if len(sys.argv) > 4 else "https://url.163.com/MN2"
    cfg = Config()

    print("=" * 72)
    print(f"NET SPEED PRO CLI  |  {threads} 线程 / {duration:.0f}s / {cap_mb}MB")
    print("=" * 72)
    session = default_session(cfg.connect_timeout, cfg.read_timeout)
    info = await probe_url(session, url, cfg.connect_timeout)
    print("探测:", info.summary())
    print("最终地址:", info.final_url)
    host, port = host_port(info.final_url)
    lat = await measure_latency(host, port, count=10)
    print(f"延迟: {lat['ping']} ms  抖动: {lat['jitter']} ms  丢包: {lat['loss']}%")
    await session.close()

    last = {"t": 0}

    def on_sample(s):
        now = time.perf_counter()
        if now - last["t"] < 1.0:
            return
        last["t"] = now
        print(f"  t={s['elapsed']:5.1f}s  瞬时 {s['speed'] * 8 / 1e6:7.2f} Mbps / "
              f"{s['speed'] / 1048576:6.2f} MB/s   "
              f"平均 {s['avg'] * 8 / 1e6:7.2f} Mbps  "
              f"进度 {s['progress'] * 100:5.1f}%  活跃 "
              f"{sum(1 for t in s['threads'] if t['speed'] > 1024)}")

    t0 = time.perf_counter()
    res = await measure_download_round(
        url, threads, duration, cap_mb * 1024 * 1024, on_sample,
        on_log=lambda m: print("  [引擎]", m), write_to_disk=True,
        temp_dir=os.path.join(os.environ.get("TEMP", "."), "NetSpeedPro", "cache"))
    wall = time.perf_counter() - t0
    print("-" * 72)
    print(f"下载结果: ok={res.get('ok')} 平均 {res.get('avg_bps', 0) * 8 / 1e6:.2f} Mbps "
          f"/ {res.get('avg_bps', 0) / 1048576:.2f} MB/s")
    print(f"          峰值 {res.get('max_bps', 0) * 8 / 1e6:.2f} Mbps  "
          f"字节 {res.get('bytes', 0) / 1048576:.2f} MB  "
          f"有效时长 {res.get('duration', 0):.2f}s  墙钟 {wall:.2f}s")
    print(f"          分段 {res.get('segments')} 个  错误 {res.get('errors')}  "
          f"Range={res.get('range_supported')}")

    # 校验：字节/时长 与报告速度一致
    if res.get("duration"):
        calc = res["bytes"] / res["duration"] * 8 / 1e6
        print(f"          一致性校验: {calc:.2f} Mbps (与平均速度偏差 "
              f"{abs(calc - res['avg_bps'] * 8 / 1e6):.4f})")

    print("-" * 72)
    session = default_session(cfg.connect_timeout, cfg.read_timeout)
    chk = await check_upload_endpoint(session, cfg.upload_url)
    print("上传接口检测:", chk)
    await session.close()
    if chk["ok"]:
        up = UploadTest(cfg.upload_url, threads=4, duration=6, data_cap_bytes=100 * 1024 * 1024,
                        on_sample=lambda s: None, on_log=lambda m: print("  [上传]", m))
        r = await up.run()
        print(f"上传结果: 平均 {r['avg_bps'] * 8 / 1e6:.2f} Mbps / "
              f"{r['avg_bps'] / 1048576:.2f} MB/s  峰值 {r['max_bps'] * 8 / 1e6:.2f} Mbps  "
              f"字节 {r['bytes'] / 1048576:.2f} MB")
    print("=" * 72)


if __name__ == "__main__":
    asyncio.run(main())