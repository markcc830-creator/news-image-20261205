#!/usr/bin/env python3
"""Write the 5 December 2026 news image to /output/entry.png.

The image (entry.png, in this repository) is a front page drawn by
draw_news_image.py from real 5 December 2026 headlines. This program
only copies it: no network, deterministic, same bytes on every run.
"""
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))


def main() -> None:
    src = os.path.join(HERE, "entry.png")
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    dst = os.path.join(outdir, "entry.png")
    shutil.copyfile(src, dst)
    print(f"wrote {dst} ({os.path.getsize(dst)} bytes)")


if __name__ == "__main__":
    main()
