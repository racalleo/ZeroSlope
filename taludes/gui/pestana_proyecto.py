"""Pestaña Proyecto: datos generales, país, norma y condición."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit, QVBoxLayout, QWidget

from ..motor.normas import NORMAS
from . import estilo

PAISES = {"Ecuador": ["NEC", "Personalizada"],
          "Colombia": ["NSR-10", "Personalizada"],
          "Perú": ["CE.020", "Personalizada"],
          "Otro": ["Personalizada"]}
CONDICIONES = {"Permanente": "permanente", "Temporal": "temporal"}
ETIQUETAS = (("proyecto", "Proyecto"), ("ubicacion", "Ubicación"), ("cliente", "Cliente"),
             ("calculista", "Calculista"), ("fecha", "Fecha"))
UNIDADES = "m, tonf/m, tonf/m³, tonf/m², grados. γ_w = 1.0 tonf/m³"


class PestanaProyecto(QWidget):
    def __init__(self, documento, mensaje):
        super().__init__()
        self.documento = documento
        self.mensaje = mensaje
        self._refrescando = False
        self.campos: dict[str, QLineEdit] = {}

        raiz = QHBoxLayout(self)
        raiz.setContentsMargins(10, 8, 10, 8)
        col = QWidget()
        col.setMaximumWidth(760)
        lay = QVBoxLayout(col)
        lay.setContentsMargins(0, 0, 0, 0)
        raiz.addWidget(col, 1)
        raiz.addStretch(1)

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
        gl.addWidget(estilo.nota(UNIDADES), 0, 0)
        lay.addWidget(g)
        lay.addStretch(1)

        documento.suscribir(self._refrescar)
        self._refrescar()

    # ------------------------------------------------------------------ edición
    @property
    def _proyecto(self):
        return self.documento.proyecto

    def _editar_dato(self, clave: str, texto: str):
        if self._refrescando or self._proyecto.datos.get(clave) == texto:
            return
        self.documento.editar(f"Editar {clave}", lambda p: p.datos.__setitem__(clave, texto), fusionar=True)

    def _notas_cambiaron(self):
        if self._refrescando:
            return
        texto = self.notas.toPlainText()
        if self._proyecto.datos.get("notas") != texto:
            self.documento.editar("Editar notas", lambda p: p.datos.__setitem__("notas", texto), fusionar=True)

    def _pais_elegido(self, _i=None):
        pais = self.combo_pais.currentText()
        normas = PAISES[pais]

        def aplicar(p):
            p.pais = pais
            if p.norma not in normas:
                p.norma = normas[0]

        self.documento.editar("Cambiar país", aplicar)

    def _norma_elegida(self, _i=None):
        norma = self.combo_norma.currentText()
        if norma in NORMAS:
            self.documento.editar("Cambiar norma", lambda p: setattr(p, "norma", norma))

    def _condicion_elegida(self, _i=None):
        cond = CONDICIONES[self.combo_condicion.currentText()]
        self.documento.editar("Cambiar condición", lambda p: setattr(p, "condicion", cond))

    # ------------------------------------------------------------------ refresco
    def _refrescar(self):
        p = self._proyecto
        self._refrescando = True
        try:
            for clave, e in self.campos.items():
                if e.text() != p.datos.get(clave, ""):
                    e.setText(p.datos.get(clave, ""))
            if self.notas.toPlainText() != p.datos.get("notas", ""):
                self.notas.setPlainText(p.datos.get("notas", ""))
            pais = p.pais if p.pais in PAISES else "Otro"
            self.combo_pais.setCurrentText(pais)
            self.combo_norma.clear()
            self.combo_norma.addItems(PAISES[pais])
            self.combo_norma.setCurrentText(p.norma)
            self.combo_condicion.setCurrentText(next(k for k, v in CONDICIONES.items() if v == p.condicion))
        finally:
            self._refrescando = False
