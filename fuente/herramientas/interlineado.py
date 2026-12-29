# -*- coding: utf-8 -*-
"""Hace Figtree-Texto.ttf: la Figtree Medium con un 12 % más de alto de línea en la propia letra.   (pip install fonttools)

Con <linespacing> mayor que 1, Kodi cuenta una línea de menos en los cuadros de texto de alto automático y desplaza
sinopsis que caben enteras. Con el aire dentro de la letra y <linespacing> a 1, cuenta bien."""
from pathlib import Path

from fontTools.ttLib import TTFont

D = Path(__file__).resolve().parent / "fuentes"
f = TTFont(D / "Figtree-Medium.ttf")
h, o = f["hhea"], f["OS/2"]
mas = round((h.ascent - h.descent) * .06)
h.ascent, h.descent = h.ascent + mas, h.descent - mas
o.sTypoAscender, o.sTypoDescender = h.ascent, h.descent
o.usWinAscent, o.usWinDescent = h.ascent, -h.descent
for n in f["name"].names:
    if n.nameID in (1, 4, 6, 16):
        n.string = n.toUnicode().replace("Figtree", "FigtreeTexto")
f.save(D / "Figtree-Texto.ttf")
