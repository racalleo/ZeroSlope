"""Definir > Estratos: el material de cada estrato (de arriba hacia abajo) sobre el perfil del talud."""

from __future__ import annotations

from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel

from .. import estilo, herramientas as h
from ..lienzo_talud import LienzoModelo
from .base import DialogoDefinir


class LienzoEstratos(LienzoModelo):
    """Perfil del talud de solo lectura: un clic sobre un estrato lo selecciona."""

    def __init__(self, documento, mensaje=None):
        super().__init__(documento, mensaje)
        self.al_seleccionar_estrato = None
        self.bind("<Button-1>", self._clic)

    def _clic(self, ev):
        e = h.estrato_en_punto(self.documento.proyecto, self.vista, ev.x, ev.y)
        self.seleccionar_estrato(e)

    def seleccionar_estrato(self, e: int | None, notificar: bool = True):
        self.estrato_sel = e
        self.redibujar()
        if notificar and e is not None and self.al_seleccionar_estrato:
            self.al_seleccionar_estrato(e)


class DialogoEstratos(DialogoDefinir):
    TAMANO = (860, 460)

    def __init__(self, documento, parent=None, mensaje=None):
        super().__init__(documento, "Asignar materiales a los estratos", parent, mensaje)
        self._refrescando = False
        self.combos_estrato: list[QComboBox] = []

        fila = QHBoxLayout()
        izq, lay = estilo.columna_izquierda(280)
        self.grupo_estratos, self.lay_estratos = estilo.grupo("Estratos (de arriba hacia abajo)")
        lay.addWidget(self.grupo_estratos)
        lay.addWidget(estilo.nota("Clic sobre un estrato del dibujo para elegirlo. Los materiales se definen en "
                                  "Definir > Materiales."))
        lay.addStretch(1)
        fila.addWidget(izq)
        self.lienzo = LienzoEstratos(documento, self.mensaje)
        self.lienzo.al_seleccionar_estrato = self.seleccionar
        fila.addWidget(self.lienzo, 1)
        self.cuerpo.addLayout(fila, 1)

        documento.suscribir(self._refrescar)
        self._refrescar()

    def seleccionar(self, e: int) -> None:
        if 0 <= e < len(self.combos_estrato):
            self.combos_estrato[e].setFocus()

    def _material_elegido(self, estrato: int, indice: int):
        try:
            self.documento.editar("Asignar material", lambda p: p.asignar_material(estrato, indice))
        except ValueError as e:
            self.mensaje(str(e))
            self._refrescar()

    def _refrescar(self):
        if self._refrescando:
            return
        self._refrescando = True
        try:
            p = self.documento.proyecto
            lay = self.lay_estratos
            n = len(p.asignacion)
            if len(self.combos_estrato) != n:
                while lay.count():
                    w = lay.takeAt(0).widget()
                    if w is not None:
                        w.deleteLater()
                self.combos_estrato = []
                for e in range(n):
                    lay.addWidget(QLabel(f"Estrato {e + 1}"), e, 0)
                    c = QComboBox()
                    c.activated.connect(lambda idx, k=e: self._material_elegido(k, idx))
                    lay.addWidget(c, e, 1)
                    self.combos_estrato.append(c)
                lay.setColumnStretch(1, 1)
            nombres = [m.nombre for m in p.materiales]
            for e, c in enumerate(self.combos_estrato):
                if [c.itemText(k) for k in range(c.count())] != nombres:
                    c.clear()
                    c.addItems(nombres)
                if 0 <= p.asignacion[e] < len(nombres):
                    c.setCurrentIndex(p.asignacion[e])
        finally:
            self._refrescando = False
