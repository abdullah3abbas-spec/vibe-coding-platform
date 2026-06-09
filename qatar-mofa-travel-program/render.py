#!/usr/bin/env python3
import pathlib, sys
from playwright.sync_api import sync_playwright

CHROME = "/opt/pw-browsers/chromium-1194/chrome-linux/chrome"
ROOT = pathlib.Path(__file__).parent.resolve()

# assemble final.html (inline the map svg)
tpl = (ROOT / "template.html").read_text()
svg = (ROOT / "map.svg").read_text()
html = tpl.replace("<!--MAP_SVG-->", svg)
(ROOT / "final.html").write_text(html)

url = (ROOT / "final.html").as_uri()
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
    pg = b.new_page()
    pg.goto(url, wait_until="networkidle")
    pg.emulate_media(media="print")
    pg.evaluate("document.fonts.ready")
    pg.pdf(path=str(ROOT / "travel-program-june-2026.pdf"),
           width="210mm", height="297mm",
           print_background=True, prefer_css_page_size=True,
           margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
    # full-page PNG proof at A4 px (~96dpi *  scale)
    pg2 = b.new_page(viewport={"width": 794, "height": 1123}, device_scale_factor=2)
    pg2.goto(url, wait_until="networkidle")
    pg2.evaluate("document.fonts.ready")
    pg2.screenshot(path=str(ROOT / "proof.png"), clip={"x":0,"y":0,"width":794,"height":1123})
    b.close()

# verify page count
import pikepdf
n = len(pikepdf.open(str(ROOT / "travel-program-june-2026.pdf")).pages)
print("PDF pages:", n)
if n != 1:
    print("ERROR: expected 1 page"); sys.exit(1)
print("OK")
