"""压力测试引擎冒烟：真实网络传输，0.5 GB / 30 秒，验证结束条件与结果字段。"""
import sys
import time

sys.path.insert(0, ".")
sys.path.insert(0, "src")

from core.config import Config
from core.engine import SpeedEngine

cfg = Config.load()
engine = SpeedEngine(cfg)
engine.start()

started = time.time()
print("start_stress:", engine.start_stress(direction="download", cap_gb=0.5, duration=30, threads=16))

samples = 0
last_progress = 0.0
finished = None
while time.time() - started < 120:
    for e in engine.drain():
        t = e.get("type")
        if t == "sample":
            samples += 1
            last_progress = float(e.get("progress") or 0)
            if samples % 10 == 0:
                print(f"  sample#{samples} bytes={e.get('bytes')} speed={e.get('speed'):.0f} "
                      f"progress={last_progress:.3f} elapsed={e.get('elapsed'):.1f}")
        elif t == "phase":
            print("phase:", e.get("text"))
        elif t == "log":
            print("log:", e.get("message"))
        elif t == "error":
            print("error:", e.get("message"))
        elif t == "finished":
            finished = e.get("result") or {}
    if finished:
        break
    time.sleep(0.2)

if not finished:
    print("!! 未在 120 秒内结束")
    engine.stop()
else:
    print("finished: kind=%s dir=%s bytes_dl=%s dl_avg=%.0f dl_max=%.0f dur=%.1f cancelled=%s ok=%s"
          % (finished.get("kind"), finished.get("stress_direction"), finished.get("bytes_dl"),
             finished.get("dl_avg") or 0, finished.get("dl_max") or 0, finished.get("duration") or 0,
             finished.get("cancelled"), finished.get("ok")))
    print("cap_gb:", finished.get("cap_gb"), "notes:", finished.get("notes"))
print("samples:", samples)
engine.shutdown()
