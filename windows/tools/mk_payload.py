"""把 dist\\NET SPEED PRO 打包成 installer\\payload.zip"""
import os
import time
import zipfile

APP = r"dist\NET SPEED PRO"
OUT = r"installer\payload.zip"


def main() -> None:
    if os.path.exists(OUT):
        os.remove(OUT)
    files = []
    for root, _dirs, fs in os.walk(APP):
        for f in fs:
            p = os.path.join(root, f)
            files.append((p, os.path.relpath(p, APP)))
    t0 = time.time()
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for i, (p, rel) in enumerate(files):
            z.write(p, rel)
            if i % 200 == 0:
                print("  %d/%d %s" % (i, len(files), rel), flush=True)
    size = os.path.getsize(OUT) / 1048576
    print("payload.zip: %.1f MB, %d files, %.1fs" % (size, len(files), time.time() - t0))


if __name__ == "__main__":
    main()