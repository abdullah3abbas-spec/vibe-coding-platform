#!/usr/bin/env python3
"""Convert CFF-flavored OTF -> TrueType glyf TTF so Chromium embeds it in PDF.
Standard cu2qu-based conversion (cubic Beziers -> quadratic)."""
import sys
from fontTools.ttLib import TTFont, newTable
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen

MAX_ERR = 1.0  # in font units (UPM-relative); 1.0 is visually lossless

def glyphs_to_quadratic(glyphs, max_err):
    quad = {}
    for name in glyphs.keys():
        pen = TTGlyphPen(glyphs)
        glyphs[name].draw(Cu2QuPen(pen, max_err, reverse_direction=True))
        quad[name] = pen.glyph()
    return quad

def otf_to_ttf(font):
    assert font.sfntVersion == "OTTO"
    glyphOrder = font.getGlyphOrder()
    glyphs = {n: font.getGlyphSet()[n] for n in glyphOrder}
    quad = glyphs_to_quadratic(glyphs, MAX_ERR)

    font["loca"] = newTable("loca")
    font["glyf"] = glyf = newTable("glyf")
    glyf.glyphOrder = glyphOrder
    glyf.glyphs = quad
    # build maxp/head fields for TrueType
    for g in quad.values():
        g.recalcBounds(glyf)

    head = font["head"]
    head.indexToLocFormat = 0
    head.glyphDataFormat = 0

    maxp = newTable("maxp")
    maxp.tableVersion = 0x00010000
    maxp.maxZones = 1
    maxp.maxTwilightPoints = 0
    maxp.maxStorage = 0
    maxp.maxFunctionDefs = 0
    maxp.maxInstructionDefs = 0
    maxp.maxStackElements = 0
    maxp.maxSizeOfInstructions = 0
    maxp.maxComponentElements = max(
        (len(getattr(g, "components", [])) for g in quad.values()), default=0)
    font["maxp"] = maxp
    maxp.recalc(font)

    post = font.get("post")
    if post is not None:
        post.formatType = 3.0  # no glyph names needed for embedding
    # drop CFF tables
    for t in ("CFF ", "VORG"):
        if t in font:
            del font[t]
    font.sfntVersion = "\000\001\000\000"

if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    f = TTFont(src)
    otf_to_ttf(f)
    f.save(dst)
    print("converted", src, "->", dst)
