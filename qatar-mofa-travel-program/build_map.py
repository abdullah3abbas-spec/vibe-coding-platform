#!/usr/bin/env python3
"""Generate an accurate equirectangular vector SVG of the Paris + Geneva missions."""
import json, math

# ---- projection ---------------------------------------------------------
LON_MIN, LON_MAX = -11.0, 55.0
LAT_MIN, LAT_MAX = 21.0, 59.0
W, H = 1000.0, 700.0

# map panel size (mm) — only the ratio matters; keep in sync with .map-panel CSS
PANEL_W, PANEL_H = 178.0, 116.0

def project(lon, lat):
    x = (lon - LON_MIN) / (LON_MAX - LON_MIN) * W
    y = (LAT_MAX - lat) / (LAT_MAX - LAT_MIN) * H
    return x, y

# ---- cities -------------------------------------------------------------
CITIES = {
    "doha":   (51.53, 25.29),
    "paris":  (2.35, 48.86),
    "zurich": (8.54, 47.37),
    "geneva": (6.14, 46.20),
}
P = {k: project(*v) for k, v in CITIES.items()}

# ---- land paths ---------------------------------------------------------
def land_paths():
    data = json.load(open("ne_110m.geojson"))
    out = []
    for feat in data["features"]:
        geom = feat["geometry"]
        if geom is None:
            continue
        polys = []
        if geom["type"] == "Polygon":
            polys = [geom["coordinates"]]
        elif geom["type"] == "MultiPolygon":
            polys = geom["coordinates"]
        for poly in polys:
            for ring in poly:
                # cull to a wide window so land fills the panel edge-to-edge
                lons = [c[0] for c in ring]
                lats = [c[1] for c in ring]
                if max(lons) < -30 or min(lons) > 92:
                    continue
                if max(lats) < 4 or min(lats) > 72:
                    continue
                pts = []
                for lon, lat in ring:
                    x, y = project(lon, lat)
                    pts.append(f"{x:.1f},{y:.1f}")
                if len(pts) > 2:
                    out.append("M" + "L".join(pts) + "Z")
    return out

# ---- quadratic arc with a northward "lift" ------------------------------
def arc(a, b, lift):
    ax, ay = P[a]; bx, by = P[b]
    mx, my = (ax + bx) / 2, (ay + by) / 2
    dx, dy = bx - ax, by - ay
    chord = math.hypot(dx, dy)
    # unit perpendicular; choose the one pointing up (smaller y)
    px, py = -dy / chord, dx / chord
    if py > 0:
        px, py = -px, -py
    cx, cy = mx + px * lift * chord, my + py * lift * chord
    # point on the curve at t=0.5 (for placing the route tag)
    tx = 0.25 * ax + 0.5 * cx + 0.25 * bx
    ty = 0.25 * ay + 0.5 * cy + 0.25 * by
    return (cx, cy), (tx, ty)

def fmt(x): return f"{x:.1f}"

def build():
    paths = land_paths()
    dohax, dohay = P["doha"]
    parx, pary = P["paris"]
    zurx, zury = P["zurich"]
    genx, geny = P["geneva"]

    (pcx, pcy), (ptx, pty) = arc("doha", "paris", 0.18)
    (zcx, zcy), (ztx, zty) = arc("doha", "zurich", 0.11)

    s = []
    # Auto-fit the viewBox to the panel ratio: contain every city + label with
    # margin, then expand the shorter axis (into surrounding sea/land) so the
    # composition fills the panel edge-to-edge with no cropping or distortion.
    cx0, cy0, cx1, cy1 = 150, 157, 1061, 635   # content bounds (city + labels)
    m = 46
    cx0 -= m; cy0 -= m; cx1 += m; cy1 += m
    cw, ch = cx1 - cx0, cy1 - cy0
    ccx, ccy = (cx0 + cx1) / 2, (cy0 + cy1) / 2
    R = PANEL_W / PANEL_H
    if R >= cw / ch:
        vw, vh = ch * R, ch
    else:
        vw, vh = cw, cw / R
    vx, vy = ccx - vw / 2, ccy - vh / 2
    vb = f"{vx:.0f} {vy:.0f} {vw:.0f} {vh:.0f}"
    print("viewBox:", vb, "panel ratio", round(R, 3))
    s.append(f'<svg class="map-svg" viewBox="{vb}" '
             'xmlns="http://www.w3.org/2000/svg" '
             'preserveAspectRatio="xMidYMid meet" role="img" '
             'aria-label="خريطة مسارات الرحلات">')
    s.append('<defs>')
    s.append('<linearGradient id="sea" x1="0" y1="0" x2="0" y2="1">'
             '<stop offset="0" stop-color="#FDFCFB"/>'
             '<stop offset="1" stop-color="#F7EFF1"/></linearGradient>')
    s.append('<radialGradient id="doharing" cx="0.5" cy="0.5" r="0.5">'
             '<stop offset="0" stop-color="#8A1538"/>'
             '<stop offset="1" stop-color="#6E0F2C"/></radialGradient>')
    s.append('</defs>')

    # sea (oversized to cover the full viewBox window)
    s.append('<rect x="-300" y="60" width="2200" height="720" fill="url(#sea)"/>')

    # land
    s.append('<g fill="#ECDCDF" stroke="#FCFBF9" stroke-width="0.7" '
             'stroke-linejoin="round">')
    for d in paths:
        s.append(f'<path d="{d}"/>')
    s.append('</g>')

    # faint gold ground connector Zurich -> Geneva
    s.append(f'<path d="M{fmt(zurx)},{fmt(zury)} L{fmt(genx)},{fmt(geny)}" '
             'fill="none" stroke="#B08D4C" stroke-width="1.4" '
             'stroke-dasharray="1 4" stroke-linecap="round" opacity="0.7"/>')

    # flight arcs (maroon dashed)
    arc_style = ('fill="none" stroke="#8A1538" stroke-width="2.2" '
                 'stroke-dasharray="7 5" stroke-linecap="round"')
    s.append(f'<path d="M{fmt(dohax)},{fmt(dohay)} Q{fmt(pcx)},{fmt(pcy)} '
             f'{fmt(parx)},{fmt(pary)}" {arc_style}/>')
    s.append(f'<path d="M{fmt(dohax)},{fmt(dohay)} Q{fmt(zcx)},{fmt(zcy)} '
             f'{fmt(zurx)},{fmt(zury)}" {arc_style}/>')

    # ---- route tags (white pill + maroon border, mono) ----
    def tag(cx, cy, label):
        cy = cy
        w, h = 46, 21
        x = cx - w / 2
        y = cy - h / 2
        return (f'<g>'
                f'<rect x="{fmt(x)}" y="{fmt(y)}" width="{w}" height="{h}" rx="5" '
                f'fill="#FFFFFF" stroke="#8A1538" stroke-width="1.3"/>'
                f'<text x="{fmt(cx)}" y="{fmt(cy+0.5)}" class="m-tag" '
                f'text-anchor="middle" dominant-baseline="middle">{label}</text>'
                f'</g>')
    s.append(tag(ptx, pty - 10, "M-01"))
    s.append(tag(ztx, zty + 12, "M-02"))

    # ---- European pins (ring r6 + r2.8) with leader lines + labels ----
    def euro_pin(x, y, label, lx, ly, anchor):
        g = ['<g>']
        # leader line from pin to label anchor
        g.append(f'<line x1="{fmt(x)}" y1="{fmt(y)}" x2="{fmt(lx)}" y2="{fmt(ly+4)}" '
                 'stroke="#8A7F83" stroke-width="0.9"/>')
        g.append(f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="6" fill="none" '
                 'stroke="#8A1538" stroke-width="2"/>')
        g.append(f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="2.8" fill="#8A1538"/>')
        g.append(f'<text x="{fmt(lx)}" y="{fmt(ly)}" class="city" '
                 f'text-anchor="{anchor}">{label}</text>')
        g.append('</g>')
        return "".join(g)

    # باريس above-left ; زيوريخ above-right ; جنيف below-left
    s.append(euro_pin(parx, pary, "باريس", parx - 12, pary - 16, "end"))
    s.append(euro_pin(zurx, zury, "زيوريخ", zurx + 12, zury - 16, "start"))

    # ---- Geneva: maroon star (the event) ----
    def star(cx, cy, ro, ri, points=5, rot=-90):
        pts = []
        for i in range(points * 2):
            r = ro if i % 2 == 0 else ri
            ang = math.radians(rot + i * 180 / points)
            pts.append(f"{cx + r*math.cos(ang):.1f},{cy + r*math.sin(ang):.1f}")
        return "M" + "L".join(pts) + "Z"
    s.append(f'<line x1="{fmt(genx)}" y1="{fmt(geny)}" '
             f'x2="{fmt(genx-12)}" y2="{fmt(geny+22)}" '
             'stroke="#8A7F83" stroke-width="0.9"/>')
    s.append(f'<path d="{star(genx, geny, 8.2, 3.4)}" fill="#8A1538" '
             'stroke="#FCFBF9" stroke-width="0.8" stroke-linejoin="round"/>')
    s.append(f'<text x="{fmt(genx-12)}" y="{fmt(geny+26)}" class="city" '
             'text-anchor="end">جنيف</text>')

    # ---- Doha: origin double ring + label + sub ----
    s.append(f'<circle cx="{fmt(dohax)}" cy="{fmt(dohay)}" r="9" '
             'fill="none" stroke="#8A1538" stroke-width="2.2"/>')
    s.append(f'<circle cx="{fmt(dohax)}" cy="{fmt(dohay)}" r="4.2" '
             'fill="url(#doharing)"/>')
    # labels to the right (east, over the open Gulf) — clear of the arrival arcs
    # and lifted off the panel's bottom edge
    s.append(f'<text x="{fmt(dohax+14)}" y="{fmt(dohay-9)}" class="city origin" '
             'text-anchor="start">الدوحة</text>')
    s.append(f'<text x="{fmt(dohax+14)}" y="{fmt(dohay+6)}" class="origin-sub" '
             'text-anchor="start">نقطة الانطلاق</text>')

    s.append('</svg>')
    svg = "\n".join(s)
    open("map.svg", "w").write(svg)
    print("map.svg written:", len(svg), "bytes,", len(paths), "land rings")

if __name__ == "__main__":
    build()
