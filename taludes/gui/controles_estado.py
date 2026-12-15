"""Controles de la barra de estado para el dibujo: coordenadas del cursor y ajuste a la grilla (casilla y paso)."""

from __future__ import annotations

import math

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QLineEdit, QSizePolicy, QWidget


class ControlesLienzo(QWidget):
    """Gobierna el ajuste de los lienzos editables (`ajuste` y `paso`) y muestra las coordenadas de cualquiera."""

    def __init__(self, editables, mensaje=None, otros=()):
        super().__init__()
        self.editables = list(editables)
        self.mensaje = mensaje or (lambda texto: None)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        self.etiqueta_coord = QLabel("")
        self.etiqueta_coord.setMinimumWidth(150)
        self.etiqueta_coord.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        lay.addWidget(self.etiqueta_coord)
        self.casilla = QCheckBox("Ajuste")
        self.casilla.setToolTip("Ajustar a grilla los puntos que se dibujan o se arrastran")
        self.casilla.setChecked(True)
        self.casilla.toggled.connect(self._ajuste)
        lay.addWidget(self.casilla)
        self.campo_paso = QLineEdit("0.5")
        self.campo_paso.setObjectName("paso")
        self.campo_paso.setToolTip("Paso de la grilla (m)")
        self.campo_paso.setFixedWidth(46)
        self.campo_paso.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.campo_paso.editingFinished.connect(self._paso)
        lay.addWidget(self.campo_paso)
        lay.addWidget(QLabel("m"))
        for lienzo in [*self.editables, *otros]:
            lienzo.al_coordenadas = self.coordenadas

    def coordenadas(self, x, y):
        self.etiqueta_coord.setText("" if x is None else f"x = {x:.2f} m   y = {y:.2f} m")

    def _ajuste(self, activo: bool):
        for lienzo in self.editables:
            lienzo.ajuste = activo

    def _paso(self):
        actual = self.editables[0].paso
        try:
            v = float(self.campo_paso.text().replace(",", "."))
            if not (math.isfinite(v) and v > 0):
                raise ValueError
        except ValueError:
            self.campo_paso.setText(f"{actual:g}")
            self.mensaje("El paso debe ser un número mayor que 0.")
            return
        for lienzo in self.editables:
            lienzo.paso = v
            lienzo.redibujar()
