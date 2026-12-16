"""Explorador del modelo: el árbol del panel derecho (geometría, estratos, materiales, cargas, norma, análisis y
resultados). Un clic selecciona; doble clic abre la ventana de definición o el modo que corresponda.

Cada elemento lleva una clave en forma de tupla: ("superficie",), ("contacto", k), ("freatico",), ("estrato", e),
("material", i), ("carga", "puntual" | "distribuida", i), ("norma",), ("analisis",), ("resultados",) y, para los
nodos que agrupan, ("grupo", nombre).
"""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QTreeWidget, QTreeWidgetItem

from .. import unidades
from ..formato import fs_texto
from ..motor.analisis import NOMBRES_METODOS
from . import tema, tramas
from .tablas import fmt, fmt_u

ROL = Qt.ItemDataRole.UserRole


class Explorador(QTreeWidget):
    def __init__(self, documento):
        super().__init__()
        self.documento = documento
        self.al_elegir = None            # (clave) con un clic
        self.al_activar = None           # (clave) con doble clic
        self._cerrados: set[tuple] = set()
        self._refrescando = False
        self.setHeaderHidden(True)
        self.setIconSize(QSize(22, 14))
        self.setIndentation(16)
        self.setExpandsOnDoubleClick(False)
        self.itemClicked.connect(lambda it, _c: self._avisar(self.al_elegir, it))
        self.itemDoubleClicked.connect(lambda it, _c: self._avisar(self.al_activar, it))
        self.itemCollapsed.connect(lambda it: self._anotar(it, True))
        self.itemExpanded.connect(lambda it: self._anotar(it, False))
        documento.suscribir(self.refrescar)
        tema.suscribir(self.refrescar)
        self.refrescar()

    # ------------------------------------------------------------------ claves
    @staticmethod
    def clave(it: QTreeWidgetItem) -> tuple:
        v = it.data(0, ROL)
        return tuple(v) if v is not None else ()

    def elementos(self) -> list[QTreeWidgetItem]:
        out, pila = [], [self.topLevelItem(i) for i in range(self.topLevelItemCount())]
        while pila:
            it = pila.pop(0)
            out.append(it)
            pila[0:0] = [it.child(k) for k in range(it.childCount())]
        return out

    def elemento(self, clave: tuple) -> QTreeWidgetItem | None:
        return next((it for it in self.elementos() if self.clave(it) == tuple(clave)), None)

    def _avisar(self, fn, it):
        if fn and not self._refrescando:
            fn(self.clave(it))

    def _anotar(self, it, cerrado: bool):
        if self._refrescando:
            return
        (self._cerrados.add if cerrado else self._cerrados.discard)(self.clave(it))

    # ------------------------------------------------------------------ contenido
    def _nodo(self, padre, texto: str, clave: tuple, icono: QIcon | None = None) -> QTreeWidgetItem:
        it = QTreeWidgetItem([texto])
        it.setData(0, ROL, clave)
        it.setToolTip(0, texto)
        if icono is not None:
            it.setIcon(0, icono)
        if padre is None:
            self.addTopLevelItem(it)
        else:
            padre.addChild(it)
        return it

    def _muestra(self, m) -> QIcon:
        return QIcon(tramas.muestra(m.color, m.trama, tema.actual(), 22, 14))

    def refrescar(self) -> None:
        actual = self.clave(self.currentItem()) if self.currentItem() is not None else None
        self._refrescando = True
        try:
            self.clear()
            p = self.documento.proyecto
            sis = p.unidades
            geo = self._nodo(None, "Geometría", ("grupo", "geometria"))
            self._nodo(geo, f"Superficie ({len(p.superficie)} puntos)", ("superficie",))
            con = self._nodo(geo, f"Contactos ({len(p.contactos)})", ("grupo", "contactos"))
            for k, c in enumerate(p.contactos):
                self._nodo(con, f"Contacto {k + 1} ({len(c)} puntos)", ("contacto", k))
            nf = p.nivel_freatico
            self._nodo(geo, f"Nivel freático ({len(nf)} puntos)" if nf is not None else "Nivel freático (ninguno)",
                       ("freatico",))

            est = self._nodo(None, "Estratos", ("grupo", "estratos"))
            for e, i in enumerate(p.asignacion):
                m = p.materiales[i] if 0 <= i < len(p.materiales) else None
                self._nodo(est, f"Estrato {e + 1} - {m.nombre if m else '?'}", ("estrato", e),
                           self._muestra(m) if m else None)

            mats = self._nodo(None, "Materiales", ("grupo", "materiales"))
            for i, m in enumerate(p.materiales):
                self._nodo(mats, m.nombre, ("material", i), self._muestra(m))

            n = len(p.cargas_puntuales) + len(p.cargas_distribuidas)
            car = self._nodo(None, f"Cargas ({n})", ("grupo", "cargas"))
            for i, c in enumerate(p.cargas_puntuales):
                self._nodo(car, f"P = {fmt_u(c['P'], 'fuerza', sis)} {unidades.etiqueta('fuerza', sis)} en x = "
                                f"{fmt(c['x'])} m", ("carga", "puntual", i))
            for i, c in enumerate(p.cargas_distribuidas):
                self._nodo(car, f"q = {fmt_u(c['q'], 'presion', sis)} {unidades.etiqueta('presion', sis)} de "
                                f"{fmt(c['x_ini'])} a {fmt(c['x_fin'])} m", ("carga", "distribuida", i))

            self._nodo(None, f"Norma y sismo: {p.norma}, {p.condicion}", ("norma",))
            modo = "búsqueda del círculo crítico" if p.analisis["modo"] == "busqueda" else "círculo definido"
            metodos = ", ".join(NOMBRES_METODOS[m] for m in p.analisis["metodos"])
            self._nodo(None, f"Análisis: {modo} ({metodos})", ("analisis",))
            r = self.documento.resultado
            if r is None:
                estado = "desactualizados" if self.documento.resultado_desactualizado else "sin calcular"
            else:
                clave, nombre = r.nombres_metodos[0]
                v = r.estatico.verificacion(clave)
                w = r.pseudoestatico.verificacion(clave)
                estado = f"FS {fs_texto(v.fs)} / {fs_texto(w.fs)} ({nombre})"
            self._nodo(None, f"Resultados: {estado}", ("resultados",))

            for it in self.elementos():
                if it.childCount():
                    it.setExpanded(self.clave(it) not in self._cerrados)
            if actual is not None:
                it = self.elemento(actual)
                if it is not None:
                    self.setCurrentItem(it)
        finally:
            self._refrescando = False
