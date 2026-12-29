# -*- coding: utf-8 -*-
"""NebulaFlix · Filas: punto de entrada. Todo lo demás está en completo.py.

Este archivo es corto a propósito: Kodi compila el archivo principal cada vez que lo ejecuta, mientras que
los módulos que se importan quedan compilados en disco. Y si la fila ya está preparada, ni se importa.
"""
import sys

import rapidas

if __name__ == "__main__" and not rapidas.via_rapida(sys.argv):
    import completo
    completo.main()
