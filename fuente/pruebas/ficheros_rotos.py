# -*- coding: utf-8 -*-
"""Los ficheros de notas y de personas, dañados de varias maneras: tienen que rehacerse, y si están bien, no tocarse. No necesita Kodi."""
import os
import sqlite3
import sys
import tempfile
import types
from pathlib import Path

W = Path(tempfile.mkdtemp())
xbmc, xbmcvfs, completo = (types.ModuleType(n) for n in ("xbmc", "xbmcvfs", "completo"))
xbmc.LOGWARNING = xbmc.LOGDEBUG = 0
xbmc.log = lambda *a: None
xbmcvfs.translatePath = lambda p: str(W / Path(p).name) if not p.endswith("/") else f"{W}/"
completo._leer = None
sys.modules.update(xbmc=xbmc, xbmcvfs=xbmcvfs, completo=completo)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "plugin.video.nebulaflix"))
import notas  # noqa: E402
import personas  # noqa: E402

for m, tabla, crea in ((notas, "notas", "CREATE TABLE notas (tipo TEXT, tmdb INTEGER, imdb REAL, rt INTEGER, fecha INTEGER, PRIMARY KEY (tipo, tmdb)) WITHOUT ROWID"),
                       (personas, "sale", personas.ESQUEMA)):
    serie = W / f"serie_{tabla}"
    con = sqlite3.connect(serie)
    con.executescript(crea)
    con.executemany("INSERT INTO notas VALUES ('movie', ?, 7, 80, 1)" if m is notas else "INSERT INTO sale VALUES (?, 5, 1)", [(n,) for n in range(20000)])
    con.commit()
    con.close()
    ruta = Path(notas._ruta() if m is notas else xbmcvfs.translatePath(personas.RUTA))
    prepara = (lambda: notas.preparar("1")) if m is notas else personas.preparar

    def cuantos():
        con = sqlite3.connect(ruta)
        try:
            return con.execute(f"SELECT COUNT(*) FROM {tabla}").fetchone()[0]
        finally:
            con.close()

    for con_serie in (True, False):
        m.DE_SERIE = str(serie) if con_serie else str(W / "no_esta")
        espera = 20000 if con_serie else 0
        for caso in ("cortado", "vacío", "ceros", "basura"):
            m.DE_SERIE, guarda = str(serie), m.DE_SERIE
            ruta.unlink(missing_ok=True)
            prepara()
            bueno = ruta.read_bytes()
            ruta.write_bytes({"cortado": bueno[:len(bueno) // 2], "vacío": b"", "ceros": bytes(len(bueno)), "basura": bueno[:4096] + os.urandom(len(bueno) - 4096)}[caso])
            m.DE_SERIE = guarda
            prepara()
            print(tabla, "con datos de serie" if con_serie else "versión pública", caso, "bien" if cuantos() == espera else f"MAL: {cuantos()}")
    m.DE_SERIE = str(serie)
    ruta.unlink()
    prepara()
    con = sqlite3.connect(ruta)
    con.execute(f"DELETE FROM {tabla} WHERE {'tmdb' if m is notas else 'persona'} < 10")
    con.commit()
    con.close()
    prepara()  # sano: lo que ha cambiado se queda
    print(tabla, "sano", "bien" if cuantos() == 19990 else "MAL")
