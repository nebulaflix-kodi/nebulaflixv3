# -*- coding: utf-8 -*-
"""Amplía las secciones de la portada de 8 a 16 filas.

La plantilla de Skin Shortcuts (shortcuts/template.xml) solo leía widgetPath.1 a widgetPath.8. Se añaden
las filas 9 a 16 con identificadores de lista libres (24100 a 24800 + número de sección), igual que las 8
primeras (22100 a 22800), junto con sus variables de título.

Uso: python pal2neb_rows.py <carpeta de la skin>   (después de pal2neb_menus.py)
"""
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
NEW = {n: f"24{n - 8}00" for n in range(9, 17)}  # fila -> prefijo del id de la lista

p = ROOT / "shortcuts" / "template.xml"
raw = p.read_bytes().decode("utf-8")
nl = "\r\n" if "\r\n" in raw else "\n"
s = raw.replace("\r\n", "\n")

a = s.index('<other include="PersonalWidgetList">')
b = s.index("</other>", a)
block = s[a:b]

# propiedades name/target/content/sortby/sortorder de la fila 8 -> filas 9..16
props8 = [l for l in block.split("\n") if re.search(r'name="(name|target|content|sortby|sortorder)8"', l)]
assert len(props8) == 15, len(props8)
extra = []
for n in NEW:
    extra += [l.replace('name="name8"', f'name="name{n}"').replace('name="target8"', f'name="target{n}"')
              .replace('name="content8"', f'name="content{n}"').replace('name="sortby8"', f'name="sortby{n}"')
              .replace('name="sortorder8"', f'name="sortorder{n}"').replace(".8\"", f".{n}\"") for l in props8]
last = props8[-1]
block = block.replace(last + "\n", last + "\n" + "\n".join(extra) + "\n", 1)

# la fila 8 de la lista -> filas 9..16
m = re.search(r'(\t*<include content="WidgetListPoster">\n(?:(?!</include>).)*?22800\$SKINSHORTCUTS\[id\](?:(?!</include>).)*?</include>\n)', block, re.S)
assert m
row8 = m.group(1)
rows = "".join(row8.replace("sortby8]", f"sortby{n}]").replace("sortorder8]", f"sortorder{n}]")
               .replace("content8]", f"content{n}]").replace("name8]", f"name{n}]").replace("target8]", f"target{n}]")
               .replace("22800$", f"{pre}$") for n, pre in NEW.items())
block = block.replace(row8, row8 + rows, 1)
s = s[:a] + block + s[b:]

# variables de título de la fila enfocada
a = s.index('<other include="PersonalWidgetVariable">')
v = re.search(r'(\t*<variable name="WidgetLabelFocus22800\$SKINSHORTCUTS\[id\]">.*?</variable>\n)', s[a:], re.S)
assert v
var8 = v.group(1)
s = s.replace(var8, var8 + "".join(var8.replace("22800$", f"{pre}$") for pre in NEW.values()), 1)

for n, pre in NEW.items():
    assert f'"{pre}$SKINSHORTCUTS[id]"' in s and f"WidgetLabelFocus{pre}$" in s and f"widgetPath.{n}\"" in s
p.write_bytes(s.replace("\n", nl).encode("utf-8"))
print("filas por sección: 16")
