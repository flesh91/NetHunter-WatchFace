#!/usr/bin/env python3
"""fira_code.ttf without ligatures: drops the OpenType substitution table (GSUB), so sequences
like '0x', '::', '..' in the ASCII dragon and prompt stay as separate monospace glyphs.
  make_mono_font.py <FiraCode.ttf> <out.ttf>"""
import sys
from fontTools.ttLib import TTFont
f = TTFont(sys.argv[1])
for tag in ('GSUB',):
    if tag in f: del f[tag]
f['name'].setName('Fira Code NoLiga', 1, 3, 1, 0x409)
f.save(sys.argv[2]); print('font ->', sys.argv[2])
