"""Diálogo Datos del proyecto: datos generales, país, norma y condición. Los cambios van en vivo al documento."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QComboBox, QDialog, QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit, QPushButton,
                               QVBoxLayout)

from .. import unidades
from ..motor.normas import NORMAS
from ..proyecto import NORMAS_POR_PAIS
from . import estilo

PAISES = NORMAS_POR_PAIS
CONDICIONES = {"Permanente": "permanente", "Temporal": "temporal"}
ETIQUETAS = (("proyecto", "Proyecto"), ("ubicacion", "Ubicación"), ("cliente", "Cliente"),
             ("calculista", "Calculista"), ("fecha", "Fecha"))
UNIDADES = "Sistema: {sistema}. Se cambia con el botón de la esquina inferior derecha de la ventana."


class DialogoProyecto(QDialog):
    def __init__(self, documento, mensaje, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Datos del proyecto")
        self.setMinimumWidth(560)
        self.documento = documento
        self.mensaje = mensaje
        self._refrescando = False
        self.campos: dict[str, QLineEdit] = {}

        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 10, 12, 10)

        g, gl = estilo.grupo("Datos del proyecto")
        for fila, (clave, titulo) in enumerate(ETIQUETAS):
            gl.addWidget(QLabel(titulo), fila, 0)
            e = QLineEdit()
            e.textEdited.connect(lambda texto, c=clave: self._editar_dato(c, texto))
            gl.addWidget(e, fila, 1)
            self.campos[clave] = e
        gl.addWidget(QLabel("Notas"), len(ETIQUETAS), 0, Qt.AlignmentFlag.AlignTop)
        self.notas = QPlainTextEdit()
        self.notas.setFixedHeight(90)
        self.notas.textChanged.connect(self._notas_cambiaron)
        gl.addWidget(self.notas, len(ETIQUETAS), 1)
        gl.setColumnStretch(1, 1)
        lay.addWidget(g)

        g, gl = estilo.grupo("Norma y condición")
        gl.addWidget(QLabel("País"), 0, 0)
        self.combo_pais = QComboBox()
        self.combo_pais.addItems(list(PAISES))
        self.combo_pais.activated.connect(self._pais_elegido)
        gl.addWidget(self.combo_pais, 0, 1)
        gl.addWidget(QLabel("Norma"), 1, 0)
        self.combo_norma = QComboBox()
        self.combo_norma.activated.connect(self._norma_elegida)
        gl.addWidget(self.combo_norma, 1, 1)
        gl.addWidget(QLabel("Condición"), 2, 0)
        self.combo_condicion = QComboBox()
        self.combo_condicion.addItems(list(CONDICIONES))
        self.combo_condicion.activated.connect(self._condicion_elegida)
        gl.addWidget(self.combo_condicion, 2, 1)
        gl.setColumnStretch(1, 1)
        lay.addWidget(g)

        g, gl = estilo.grupo("Unidades")
        self.nota_unidades = estilo.nota(UNIDADES.format(sistema=unidades.texto_sistema(documento.proyecto.unidades)))
        gl.addWidget(self.nota_unidades, 0, 0)
        lay.addWidget(g)

        fila = QHBoxLayout()
        fila.addStretch(1)
        self.boton_aceptar = QPushButton("Aceptar")
        self.boton_aceptar.setProperty("primario", True)
        self.boton_aceptar.setMinimumWidth(100)
        self.boton_aceptar.setDefault(True)
        self.boton_aceptar.clicked.connect(self.accept)
        fila.addWidget(self.boton_aceptar)
        lay.addLayout(fila)

        documento.suscribir(self._refrescar)
        self._refrescar()

    # ------------------------------------------------------------------ edición
    @property
    def _proyecto(self):
        return self.documento.proyecto

    def _editar_dato(self, clave: str, texto: str):
        if self._refrescando or self._proyecto.datos.get(clave) == texto:
            return
        self.documento.editar(f"Editar {clave}", lambda p: p.poner_dato(clave, texto), fusionar=True)

    def _notas_cambiaron(self):
        if self._refrescando:
            return
        texto = self.notas.toPlainText()
        if self._proyecto.datos.get("notas") != texto:
            self.documento.editar("Editar notas", lambda p: p.poner_dato("notas", texto), fusionar=True)

    def _pais_elegido(self, _i=None):
        pais = self.combo_pais.currentText()
        self.documento.editar("Cambiar país", lambda p: p.poner_pais(pais))

    def _norma_elegida(self, _i=None):
        norma = self.combo_norma.currentData()
        if norma in NORMAS:
            self.documento.editar("Cambiar norma", lambda p: p.poner_norma(norma))

    def _condicion_elegida(self, _i=None):
        cond = CONDICIONES[self.combo_condicion.currentText()]
        self.documento.editar("Cambiar condición", lambda p: setattr(p, "condicion", cond))

    # ------------------------------------------------------------------ refresco
    def _refrescar(self):
        p = self._proyecto
        self._refrescando = True
        try:
            self.nota_unidades.setText(UNIDADES.format(sistema=unidades.texto_sistema(p.unidades)))
            for clave, e in self.campos.items():
                if e.text() != p.datos.get(clave, ""):
                    e.setText(p.datos.get(clave, ""))
            if self.notas.toPlainText() != p.datos.get("notas", ""):
                self.notas.setPlainText(p.datos.get("notas", ""))
            pais = p.pais if p.pais in PAISES else "Otro"
            self.combo_pais.setCurrentText(pais)
            self.combo_norma.clear()
            for n in PAISES[pais]:
                self.combo_norma.addItem(n, n)
            if p.norma not in PAISES[pais]:                # norma elegida en la pestaña Sismo, de otro país
                self.combo_norma.addItem(f"{p.norma} (de otro país)", p.norma)
            self.combo_norma.setCurrentIndex(self.combo_norma.findData(p.norma))
            self.combo_condicion.setCurrentText(next(k for k, v in CONDICIONES.items() if v == p.condicion))
        finally:
            self._refrescando = False
