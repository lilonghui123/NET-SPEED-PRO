"""打包源代码交付 zip（排除构建产物与依赖缓存）"""
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "NET_SPEED_PRO_V1.0_SourceCode.zip")

SKIP_DIRS = {"build", "dist", "__pycache__", ".git", "payload"}
SKIP_FILES = {"payload.zip"}


def main() -> None:
    files = []
    for base, dirs, fs in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in fs:
            if f in SKIP_FILES or f.endswith(".pyc"):
                continue
            p = os.path.join(base, f)
            rel = os.path.relpath(p, ROOT)
            if rel.startswith("dist" + os.sep) or rel.startswith("build" + os.sep):
                continue
            files.append((p, rel))
    files.sort(key=lambda x: x[1])
    if os.path.exists(OUT):
        os.remove(OUT)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for p, rel in files:
            z.write(p, os.path.join("NET_SPEED_PRO_V1.0", rel))
    print("source zip: %.2f MB, %d files" % (os.path.getsize(OUT) / 1048576, len(files)))


if __name__ == "__main__":
    main()