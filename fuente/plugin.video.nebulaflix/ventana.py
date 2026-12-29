# -*- coding: utf-8 -*-
"""Lo común a las ventanas propias que se quedan abiertas mientras se toca (búsqueda, filtros, calendario)."""
import xbmc
import xbmcgui
import xbmcvfs

import ficha

ATRAS = (9, 10, 92, 110)


class Ventana(xbmcgui.WindowXMLDialog):
    """Los avisos de Kodi solo apuntan qué hay que hacer; lo hace atender(), desde el bucle de abrir()."""
    XML = ""

    def __init__(self, *args, **kwargs):
        super().__init__()
        self.abierta, self.lista, self.ver, self.orden = True, False, None, None

    def onInit(self):
        if not self.lista:
            self.empezar()
            self.lista = True

    def empezar(self):
        pass

    def vuelta(self):
        pass

    def atender(self):
        if not self.lista:
            return
        if self.ver:
            tid, self.ver = self.ver, None
            self.orden = ficha.mostrar(tid)
            if self.orden:
                self.cerrar()
            return
        self.vuelta()

    def elegido(self, control):
        li = self.getControl(control).getSelectedItem()
        return li.getProperty("id") if li else ""

    def onAction(self, action):
        if action.getId() in ATRAS:
            self.cerrar()

    def cerrar(self):
        self.abierta = False
        self.close()


def abrir(clase, *args):
    casa = xbmcgui.Window(10000)
    if ficha.ocupada():
        return None
    ficha.ocupar()
    v = clase(clase.XML, xbmcvfs.translatePath("special://skin/"), "Default", "1080i")
    try:
        v.preparar(*args)
        v.show()
        mon = xbmc.Monitor()
        while v.abierta and not mon.abortRequested():
            v.atender()
            mon.waitForAbort(0.08)
        v.close()
        orden = v.orden
    finally:
        casa.clearProperty("nbVentana")
        del v
    if orden:
        ficha.ejecutar(orden)
    return orden
