"""Paso 4: renombrado general de Palantir -> Nebula / NebulaFlix (menos la licencia)."""
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
RULES = [
    ("skin.estuary.palantir", "skin.nebulaflix"),
    ("skin.Estuary Palantir", "skin.nebulaflix"),
    ("Skin.Estuary.Palantir", "Skin.NebulaFlix"),
    ("Skin Estuary Palantir", "Skin NebulaFlix"),
    ("Estuary Palantir", "NebulaFlix"),
    ("plugin.video.palantir3", "plugin.video.nebula"),
    ("Palantir 3", "Nebula"),
    ("Palantir3", "Nebula"),
    ("palantir3", "nebula"),
    ("media/Palantir/", "media/NebulaFlix/"),
    ("Palantir/", "NebulaFlix/"),
    ("PalantirSpotlight", "NebulaSpotlight"),
    ("Palantir10most", "NebulaTop10"),
    ("PALANTIR", "NEBULA"),
    ("Palantir", "Nebula"),
    ("palantir", "nebula"),
]
TEXT = {".xml", ".py", ".po", ".xsp", ".txt"}
changed = 0
for p in ROOT.rglob("*"):
    if not p.is_file() or p.suffix.lower() not in TEXT or p.name == "LICENSE.txt":
        continue
    s = p.read_text(encoding="utf-8", errors="strict")
    o = s
    for a, b in RULES:
        s = s.replace(a, b)
    s = re.sub(r"\bp3(?=[A-Z_])", "nb", s)
    if s != o:
        p.write_text(s, encoding="utf-8")
        changed += 1
print("ficheros con texto cambiado:", changed)
# ficheros y carpetas
(ROOT / "media" / "Palantir").rename(ROOT / "media" / "NebulaFlix")
for p in sorted(ROOT.rglob("*Palantir*"), key=lambda x: -len(str(x))):
    p.rename(p.with_name(p.name.replace("Palantir", "Nebula")))
left = []
for p in ROOT.rglob("*"):
    if p.is_file() and p.suffix.lower() in TEXT and p.name != "LICENSE.txt":
        for i, l in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if re.search(r"palantir|\bp3[A-Z_]|P3[A-Z]", l, re.I):
                left.append(f"{p.relative_to(ROOT)}:{i}: {l.strip()[:140]}")
print("restos:", len(left))
print("\n".join(left[:30]))
