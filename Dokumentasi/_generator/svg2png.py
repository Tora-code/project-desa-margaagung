#!/usr/bin/env python3
"""Render SVG -> PNG memakai Edge headless (Chromium). Tanpa dependensi Python."""
import os, re, subprocess, sys

OUT = r"C:\Users\Sulthonu Tora Aulia\OneDrive\Dokumen\Project Desa MargaAgung\Dokumentasi"
TMP = os.path.join(os.environ.get("TMPDIR", os.environ.get("TEMP", ".")), "svgshot")
os.makedirs(TMP, exist_ok=True)

CAND = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
]
EXE = next((c for c in CAND if os.path.exists(c)), None)
print("browser:", EXE)
if not EXE:
    sys.exit("Edge/Chrome tidak ditemukan")

count = 0
for fn in sorted(os.listdir(OUT)):
    if not fn.endswith(".svg"):
        continue
    svg_path = os.path.join(OUT, fn)
    # SVG hasil generator: <svg ... width="W" height="H" ...>
    head = open(svg_path, encoding="utf-8").read(600)
    m = re.search(r'width="(\d+)" height="(\d+)"', head)
    if not m:
        print("lewati (ukuran tidak terbaca):", fn)
        continue
    w, h = m.group(1), m.group(2)
    svg = open(svg_path, encoding="utf-8").read()
    page = os.path.join(TMP, fn.replace(".svg", ".html"))
    with open(page, "w", encoding="utf-8") as f:
        f.write(f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>'
                f'html,body{{margin:0;padding:0;background:#fff}}svg{{display:block}}</style>'
                f'</head><body>{svg}</body></html>')
    png = os.path.join(OUT, fn.replace(".svg", ".png"))
    cmd = [EXE, "--headless=new", "--disable-gpu", "--hide-scrollbars",
           "--force-device-scale-factor=2", "--no-sandbox",
           f"--screenshot={png}", f"--window-size={w},{h}",
           "file:///" + page.replace("\\", "/")]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    ok = os.path.exists(png)
    print(f"{'OK ' if ok else 'GAGAL'} {fn} -> {os.path.basename(png)} {w}x{h}", "" if ok else r.stderr[-300:])
    count += ok
print("png dibuat:", count)
