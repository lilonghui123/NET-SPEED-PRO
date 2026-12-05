"""生成应用图标 icon.ico（深色底 + 青蓝测速弧）"""
from __future__ import annotations

import math
import os

from PIL import Image, ImageDraw

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "src", "assets", "icon.ico")


def draw(size: int = 512) -> Image.Image:
    s = size * 4
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    r = int(s * 0.22)
    # 底板
    d.rounded_rectangle([int(s * 0.04), int(s * 0.04), int(s * 0.96), int(s * 0.96)],
                        radius=r, fill=(7, 13, 23, 255), outline=(20, 42, 66, 255), width=int(s * 0.012))
    # 光晕
    for i in range(30, 0, -1):
        alpha = int(6 + (30 - i) * 0.6)
        d.ellipse([s * 0.5 - s * 0.4 * i / 30, s * 0.5 - s * 0.4 * i / 30,
                   s * 0.5 + s * 0.4 * i / 30, s * 0.5 + s * 0.4 * i / 30],
                  fill=(0, 229, 255, alpha))
    # 轨道弧
    box = [int(s * 0.17), int(s * 0.17), int(s * 0.83), int(s * 0.83)]
    d.arc(box, start=150, end=390, fill=(22, 44, 68, 255), width=int(s * 0.075))
    d.arc(box, start=150, end=330, fill=(0, 229, 255, 255), width=int(s * 0.075))
    d.arc(box, start=330, end=390, fill=(45, 123, 255, 255), width=int(s * 0.075))
    # 刻度
    cx = cy = s / 2
    for i in range(13):
        ang = math.radians(150 + 240 * i / 12)
        r1, r2 = s * 0.395, s * 0.335
        w = int(s * 0.014) if i % 3 == 0 else int(s * 0.008)
        col = (140, 175, 205, 220) if i % 3 == 0 else (70, 100, 128, 180)
        d.line([cx + r1 * math.cos(ang), cy - r1 * math.sin(ang),
                cx + r2 * math.cos(ang), cy - r2 * math.sin(ang)], fill=col, width=w)
    # 中心指针
    d.line([cx, cy, cx + s * 0.20 * math.cos(math.radians(48)),
            cy - s * 0.20 * math.sin(math.radians(48))],
           fill=(255, 255, 255, 255), width=int(s * 0.022))
    d.ellipse([cx - s * 0.045, cy - s * 0.045, cx + s * 0.045, cy + s * 0.045],
              fill=(0, 229, 255, 255))
    d.ellipse([cx - s * 0.02, cy - s * 0.02, cx + s * 0.02, cy + s * 0.02],
              fill=(7, 13, 23, 255))
    return img.resize((size, size), Image.LANCZOS)


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    base = draw(512)
    base.save(OUT, format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (48, 48),
                                        (32, 32), (16, 16)])
    base.save(os.path.join(BASE, "src", "assets", "logo.png"))
    print("icon ->", OUT, os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main()