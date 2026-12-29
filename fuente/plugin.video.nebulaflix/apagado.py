# -*- coding: utf-8 -*-
"""Temporizador de apagado: al acabar este capítulo, tras dos, o en 30, 60 o 90 minutos.

Se pone desde la luna del reproductor o desde el menú de apagar; lo lleva el servicio. Al llegar, avisa durante un minuto
(script-nebulaflix-apagado.xml) y cualquier tecla lo cancela.
"""
import time

import xbmc
import xbmcgui
import xbmcvfs

XML = "script-nebulaflix-apagado.xml"
PUESTO = "nbApagar"        # «caps:2» o «hora:1798501234»
TEXTO = "nbApagarTexto"    # lo que enseña la skin
AVISO = 60
DE = "nbApagarDe"          # el vídeo que se veía al ponerlo
TARDE = 180                # si ya hace más de esto que tocaba, es que el aparato ha estado suspendido
RATON = (107, 108)         # mover el ratón solo no cuenta


def leer():
    que, _, valor = xbmcgui.Window(10000).getProperty(PUESTO).partition(":")
    try:
        return (que, float(valor)) if que in ("caps", "hora") else ("", 0)
    except ValueError:
        return "", 0


def poner(que="", valor=0):
    home = xbmcgui.Window(10000)
    home.setProperty(PUESTO, f"{que}:{valor}") if que else home.clearProperty(PUESTO)
    pintar()


def pintar():
    que, valor = leer()
    texto = ""
    if que == "caps":
        texto = "Se apaga al acabar" if valor <= 1 else f"Se apaga tras {int(valor)} capítulos"
    elif que == "hora":
        texto = f"Se apaga en {max(1, round((valor - time.time()) / 60))} min"
    home = xbmcgui.Window(10000)
    if home.getProperty(TEXTO) != texto:
        home.setProperty(TEXTO, texto)


def capitulos():
    """Cuántos faltan, contando este; 0 si no va por capítulos."""
    que, valor = leer()
    return int(valor) if que == "caps" else 0


def uno_menos():
    n = capitulos()
    if n > 1:
        poner("caps", n - 1)


def menu():
    viendo = xbmc.getCondVisibility("Player.HasVideo")
    serie = xbmc.getCondVisibility("!String.IsEmpty(VideoPlayer.Episode)")
    opciones = []
    if viendo:
        opciones.append(("Al acabar este capítulo" if serie else "Al acabar la película", ("caps", 1)))
        if serie:
            opciones.append(("Tras 2 capítulos", ("caps", 2)))
    opciones += [(f"En {m} minutos", ("hora", int(time.time()) + m * 60)) for m in (30, 60, 90)]
    puesto = xbmcgui.Window(10000).getProperty(TEXTO)
    if puesto:
        opciones.append(("No apagar", ("", 0)))
    n = xbmcgui.Dialog().contextmenu([o for o, _ in opciones])
    if n < 0:
        return
    if opciones[n][1][0] == "hora":  # la cuenta empieza al elegir, no al abrir el menú
        opciones[n] = (opciones[n][0], ("hora", int(time.time()) + int(opciones[n][0].split()[1]) * 60))
    poner(*opciones[n][1])
    xbmcgui.Window(10000).setProperty(DE, xbmc.Player().getPlayingFile() if xbmc.Player().isPlaying() else "")
    xbmcgui.Dialog().notification("Temporizador", xbmcgui.Window(10000).getProperty(TEXTO) or "Ya no se apagará", xbmcgui.NOTIFICATION_INFO, 3500, False)


class Aviso(xbmcgui.WindowXMLDialog):
    def __init__(self, *args, **kwargs):
        super().__init__()
        self.tocado = False

    def onAction(self, action):
        if action.getId() not in RATON:
            self.tocado = True


class Apagado:
    """Lo lleva el servicio."""

    def __init__(self, player, mon):
        self.player, self.mon = player, mon
        self.sin_ver, self.archivo = 0.0, ""

    def tick(self):
        que, valor = leer()
        if not que:
            return
        pintar()
        if que == "hora":
            if time.time() > valor + TARDE:
                poner()
            elif time.time() >= valor - AVISO:
                self.avisar(max(5, min(AVISO, int(valor - time.time()))))
        elif self.player.isPlaying():
            self.sin_ver = 0.0
            try:
                self.archivo = self.player.getPlayingFile()
            except RuntimeError:
                pass
        else:  # se paró a mano y no se ha puesto otra cosa
            self.sin_ver = self.sin_ver or time.time()
            if time.time() - self.sin_ver > 600:
                poner()

    def acabado(self):
        """Ha terminado de verdad lo que se estaba viendo. Devuelve si toca apagar (y lo hace)."""
        if capitulos() != 1:
            uno_menos()
            return False
        self.avisar(AVISO)
        return True

    def acabado_ajeno(self):
        """Ha terminado algo que no es de Nebula: solo cuenta si es lo que se veía al poner el temporizador."""
        if capitulos() == 1 and self.archivo and self.archivo == xbmcgui.Window(10000).getProperty(DE):
            self.avisar(AVISO)

    def avisar(self, segundos):
        poner()
        v = Aviso(XML, xbmcvfs.translatePath("special://skin/"), "Default", "1080i")
        fin = time.time() + segundos
        try:
            xbmc.executebuiltin("Dialog.Close(videoosd)")
            v.setProperty("segundos", str(segundos))
            v.show()
            while not v.tocado and time.time() < fin:
                v.setProperty("segundos", str(max(1, int(fin - time.time() + .99))))
                if self.mon.waitForAbort(.2):
                    return
            v.close()
            if v.tocado:
                return
        finally:
            del v
        if self.player.isPlaying():
            self.player.stop()
            self.mon.waitForAbort(2.5)  # que Nebula y Kodi guarden por dónde ibas
        xbmc.executebuiltin("Powerdown" if xbmc.getCondVisibility("System.CanPowerDown") else "Quit")
