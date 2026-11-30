#!/usr/bin/env python3
"""Builds nh_pixel.ttf: a retro 5x7 dot-matrix font for the clock (own bitmaps).
Glyphs: 0-9 and ':' (lit pixels), 'X' = full 5x7 grid and ';' = full 3x7 grid (the dim "unlit"
layer drawn behind the time, like an LCD). 1 pixel = 100 units, 20-unit gap between pixels."""
import sys
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
P, GAP = 100, 20
G = {'0': ["01110","10001","10011","10101","11001","10001","01110"],
     '1': ["00100","01100","00100","00100","00100","00100","01110"],
     '2': ["01110","10001","00001","00010","00100","01000","11111"],
     '3': ["11111","00010","00100","00010","00001","10001","01110"],
     '4': ["00010","00110","01010","10010","11111","00010","00010"],
     '5': ["11111","10000","11110","00001","00001","10001","01110"],
     '6': ["00110","01000","10000","11110","10001","10001","01110"],
     '7': ["11111","00001","00010","00100","01000","01000","01000"],
     '8': ["01110","10001","10001","01110","10001","10001","01110"],
     '9': ["01110","10001","10001","01111","00001","00010","01100"],
     ':': ["000","000","010","000","010","000","000"],
     'X': ["11111"]*7, ';': ["111"]*7}
NAMES = {'0':'zero','1':'one','2':'two','3':'three','4':'four','5':'five','6':'six','7':'seven',
         '8':'eight','9':'nine',':':'colon','X':'X',';':'semicolon'}
def glyph(rows):
    pen = TTGlyphPen(None)
    for ry, row in enumerate(rows):
        for rx, b in enumerate(row):
            if b != '1': continue
            x0, y1 = rx * P, (7 - ry) * P; x1, y0 = x0 + P - GAP, y1 - P + GAP
            pen.moveTo((x0, y0)); pen.lineTo((x0, y1)); pen.lineTo((x1, y1)); pen.lineTo((x1, y0)); pen.closePath()
    return pen.glyph()
def build(out):
    order = ['.notdef', 'space'] + [NAMES[c] for c in G]
    fb = FontBuilder(1000, isTTF=True); fb.setupGlyphOrder(order)
    cmap = {ord(' '): 'space'}; cmap.update({ord(c): NAMES[c] for c in G}); fb.setupCharacterMap(cmap)
    empty = TTGlyphPen(None).glyph()
    glyphs = {'.notdef': empty, 'space': empty}; glyphs.update({NAMES[c]: glyph(r) for c, r in G.items()})
    fb.setupGlyf(glyphs)
    adv = {n: (len(G[c][0]) + 1) * P for c, n in NAMES.items()}; adv.update({'.notdef': 600, 'space': 600})
    fb.setupHorizontalMetrics({n: (adv[n], 0) for n in order})
    fb.setupHorizontalHeader(ascent=800, descent=-100)
    fb.setupNameTable({'familyName': 'NH Pixel', 'styleName': 'Regular'})
    fb.setupOS2(sTypoAscender=800, sTypoDescender=-100, usWinAscent=800, usWinDescent=100)
    fb.setupPost(); fb.save(out); print('font ->', out)
if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else 'nh_pixel.ttf')
