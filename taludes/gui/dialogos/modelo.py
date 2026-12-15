"""Definir > Modelo: cota del fondo del modelo y peso unitario del agua."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLineEdit

from ... import unidades
from .. import estilo
from ..tablas import fmt, fmt_u, leer_numero, leer_u
from .base import DialogoDefinir


class DialogoModelo(DialogoDefinir):
    TAMANO = (360, 200)

    def __init__(self, documento, parent=None, mensaje=None):
        super().__init__(documento, "Definir modelo", parent, mensaje)
        self._refrescando = False
        g, gl = estilo.grupo("Modelo")
        gl.addWidget(estilo.etiqueta("y<sub>fondo</sub> (m)"), 0, 0)
        self.campo_y_fondo = QLineEdit()
        self.campo_y_fondo.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.campo_y_fondo.editingFinished.connect(self._y_fondo)
        gl.addWidget(self.campo_y_fondo, 0, 1)
        self.etiqueta_gamma_w = estilo.etiqueta("γ<sub>w</sub> (tonf/m³)")
        gl.addWidget(self.etiqueta_gamma_w, 1, 0)
        self.campo_gamma_w = QLineEdit()
        self.campo_gamma_w.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.campo_gamma_w.editingFinished.connect(self._gamma_w)
        gl.addWidget(self.campo_gamma_w, 1, 1)
        gl.addWidget(estilo.nota("y del fondo: límite inferior del modelo, bajo todo el terreno."), 2, 0, 1, 2)
        gl.setColumnStretch(1, 1)
        self.cuerpo.addWidget(g)
        self.cuerpo.addStretch(1)
        documento.suscribir(self._refrescar)
        self._refrescar()

    def _editar(self, descripcion: str, fn) -> None:
        try:
            self.documento.editar(descripcion, fn)
        except ValueError as e:
            self.mensaje(str(e))
            self._refrescar()
        else:
            self.borrar_mensaje()

    def _y_fondo(self):
        if self._refrescando:
            return
        try:
            v = leer_numero(self.campo_y_fondo.text())
        except ValueError as e:
            self.mensaje(str(e))
            self._refrescar()
            return
        if v != self.documento.proyecto.y_fondo:
            self._editar("Cambiar y_fondo", lambda p: p.poner_y_fondo(v))
        else:
            self._refrescar()

    def _gamma_w(self):
        if self._refrescando:
            return
        p = self.documento.proyecto
        try:
            v = leer_u(self.campo_gamma_w.text(), p.gamma_w, "peso_unitario", p.unidades)
        except ValueError as e:
            self.mensaje(str(e))
            self._refrescar()
            return
        if v != p.gamma_w:
            self._editar("Cambiar γ_w", lambda q: q.poner_gamma_w(v))
        else:
            self._refrescar()

    def _refrescar(self):
        if self._refrescando:
            return
        self._refrescando = True
        try:
            p = self.documento.proyecto
            self.campo_y_fondo.setText(fmt(p.y_fondo))
            self.campo_gamma_w.setText(fmt_u(p.gamma_w, "peso_unitario", p.unidades))
            self.etiqueta_gamma_w.setText(f"γ<sub>w</sub> ({unidades.etiqueta('peso_unitario', p.unidades)})")
        finally:
            self._refrescando = False
