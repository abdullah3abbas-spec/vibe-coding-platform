# برنامج التحرّكات والرحلات — Qatar MOFA Travel & Movement Program

A single-page **A4 (210×297 mm)**, Arabic **RTL**, ministerial-grade program covering two
official missions (Paris + Geneva), in the Qatar MOFA visual identity. Real **Lusail** font
embedded in the PDF.

The page is composed of just two enlarged sections that fill the sheet edge-to-edge:
**01 — the route map** and **02 — the detailed itinerary table** (no title header, no
approval boxes, no footer).

## Deliverables
- **`final.html`** — self-contained document (inline vector map SVG, `@font-face` real Lusail).
- **`travel-program-june-2026.pdf`** — print-perfect single page, Lusail embedded (verified).
- **`proof.png`** — full-page render proof.

## Pipeline
1. **`build_map.py`** — projects Natural Earth 110m countries (`ne_110m.geojson`) with an
   equirectangular projection into an accurate vector SVG (`map.svg`): land, sea gradient,
   the two flight arcs (Doha→Paris lift 0.18, Doha→Zurich lift 0.11), `M-01`/`M-02` route
   tags, city pins, the Doha origin double-ring, the Geneva event star, and the
   Zurich→Geneva ground connector. City names only — no airport codes.
2. **`template.html`** — the document shell (title block, map panel + legend, itinerary
   grid table, approval boxes, footer). `<!--MAP_SVG-->` is where the map is inlined.
3. **`otf2ttf.py`** — converts the licensed Lusail OTFs (CFF outlines) to TrueType `glyf`
   outlines (cu2qu, visually lossless). Chromium's print path embeds TrueType web fonts
   reliably but skips CFF-flavored OpenType, so this step is what makes Lusail actually
   embed in the PDF.
4. **`render.py`** — inlines the map into `final.html`, renders with Chromium
   (print media, A4, `print_background`, `prefer_css_page_size`, zero margin), and writes
   the PDF + a PNG proof. Page count is asserted to be exactly **1**.

## Rebuild
```bash
python3 otf2ttf.py fonts/Lusail-Regular.otf fonts/Lusail-Regular.ttf   # (+ Light/Medium/Bold)
python3 build_map.py        # -> map.svg
python3 render.py           # -> final.html + travel-program-june-2026.pdf + proof.png
```

## Fonts
- **Lusail** (Qatar's official government font) — `fonts/Lusail-*.otf` originals and the
  `fonts/Lusail-*.ttf` TrueType conversions used by `final.html`.
- **IBM Plex Sans** (Latin eyebrow) and **IBM Plex Mono** (times / numbers / tags).

> The Lusail font is a licensed/proprietary government typeface, included here only so the
> deliverable is self-contained for the owner.

## Verified
- Exactly one A4 page, no overflow.
- Real Lusail embedded as subsets (`*+Lusail-Regular/Medium/Bold`) — confirmed in the PDF.
- Weekdays 11=الخميس … 17=الأربعاء; **الاثنين** without hamza; all months Arabic in content
  (only the "Period" chip stays English); 14:20 → **بعد الظهر**; route arrows origin→destination;
  departures under المغادرة, arrivals under الوصول.
