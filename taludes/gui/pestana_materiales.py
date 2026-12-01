"""Pestaña Materiales: biblioteca de materiales, asignación a los estratos y vista del perfil."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QColorDialog, QComboBox, QHBoxLayout, QHeaderView, QLabel, QPushButton,
                               QTableWidgetItem, QWidget)

from ..proyecto import MaterialDatos
from . import estilo, herramientas as h
from .lienzo_talud import LienzoModelo
from .tablas import crear_tabla, fmt, leer_numero, poner_celda

CAMPOS = (("nombre", "Nombre"), ("gamma_nat", "γ<sub>nat</sub>"), ("gamma_sat", "γ<sub>sat</sub>"), ("c", "c' (tonf/m²)"),
          ("phi", "φ' (°)"), ("color", "Color"))
COL_COLOR = 5
PALETA = ("#d9c27a", "#b08a6a", "#a8b58f", "#c9b79c", "#cf9c6e", "#9a9a8e")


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


class PestanaMateriales(QWidget):
    def __init__(self, documento, mensaje):
        super().__init__()
        self.documento = documento
        self.mensaje = mensaje
        self._refrescando = False
        self._elegir_color = self._dialogo_color        # se puede sustituir en las pruebas
        self.combos_estrato: list[QComboBox] = []
        self.botones_color: list[QPushButton] = []

        raiz = QHBoxLayout(self)
        raiz.setContentsMargins(6, 6, 6, 6)
        izq, lay = estilo.columna_izquierda(470)
        raiz.addWidget(izq)

        g, gl = estilo.grupo("Biblioteca de materiales")
        self.tabla = crear_tabla(tuple(t for _, t in CAMPOS), 170)
        self.tabla.setMaximumHeight(260)
        self.tabla.itemChanged.connect(self._celda)
        gl.addWidget(self.tabla, 0, 0, 1, 2)
        b1, b2 = QPushButton("Agregar"), QPushButton("Borrar")
        b1.clicked.connect(self.agregar)
        b2.clicked.connect(self.borrar)
        gl.addWidget(b1, 1, 0)
        gl.addWidget(b2, 1, 1)
        gl.addWidget(estilo.nota("γ en tonf/m³. c' y φ' son parámetros efectivos."), 2, 0, 1, 2)
        lay.addWidget(g)

        self.grupo_estratos, self.lay_estratos = estilo.grupo("Estratos (de arriba hacia abajo)")
        lay.addWidget(self.grupo_estratos)
        lay.addStretch(1)

        self.lienzo = LienzoEstratos(documento, mensaje)
        self.lienzo.al_seleccionar_estrato = self._estrato_del_lienzo
        raiz.addWidget(estilo.tarjeta(self.lienzo), 1)

        documento.suscribir(self._refrescar)
        self._refrescar()

    @property
    def _proyecto(self):
        return self.documento.proyecto

    def _editar(self, descripcion: str, fn) -> bool:
        try:
            self.documento.editar(descripcion, fn)
        except ValueError as e:
            self.mensaje(str(e))
            self._refrescar()
            return False
        return True

    # ------------------------------------------------------------------ biblioteca
    def _celda(self, item: QTableWidgetItem):
        if self._refrescando:
            return
        i, (campo, _) = item.row(), CAMPOS[item.column()]
        try:
            valor = item.text() if campo == "nombre" else leer_numero(item.text())
        except ValueError as e:
            self.mensaje(str(e))
            self._refrescar()
            return
        self._editar("Editar material", lambda p: p.modificar_material(i, campo, valor))

    def _dialogo_color(self, actual: str) -> str | None:
        c = QColorDialog.getColor(QColor(actual), self, "Color del material")
        return c.name() if c.isValid() else None

    def _color_pulsado(self, i: int):
        nuevo = self._elegir_color(self._proyecto.materiales[i].color)
        if nuevo:
            self._editar("Cambiar color", lambda p: p.modificar_material(i, "color", nuevo))

    def agregar(self):
        n = len(self._proyecto.materiales)
        m = MaterialDatos(f"Material {n + 1}", 1.80, 1.90, 0.0, 30.0, PALETA[n % len(PALETA)])
        self._editar("Agregar material", lambda p: p.agregar_material(m))

    def borrar(self):
        filas = self.tabla.selectionModel().selectedRows()
        if not filas:
            self.mensaje("Seleccione primero una fila de la biblioteca.")
            return
        i = filas[0].row()
        self._editar("Borrar material", lambda p: p.borrar_material(i))

    # ------------------------------------------------------------------ estratos
    def _material_elegido(self, estrato: int, indice: int):
        self._editar("Asignar material", lambda p: p.asignar_material(estrato, indice))

    def _estrato_del_lienzo(self, e: int):
        if 0 <= e < len(self.combos_estrato):
            self.combos_estrato[e].setFocus()

    # ------------------------------------------------------------------ refresco
    def _refrescar(self):
        if self._refrescando:
            return
        self._refrescando = True
        try:
            p = self._proyecto
            self._llenar_tabla(p)
            self._llenar_estratos(p)
        finally:
            self._refrescando = False

    def _llenar_tabla(self, p):
        t = self.tabla
        sel = t.selectionModel().selectedRows()
        fila_sel = sel[0].row() if sel else None
        t.setRowCount(len(p.materiales))
        while len(self.botones_color) > len(p.materiales):
            self.botones_color.pop()
        for i, m in enumerate(p.materiales):
            poner_celda(t, i, 0, m.nombre, True)
            t.item(i, 0).setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            for j, clave in ((1, "gamma_nat"), (2, "gamma_sat"), (3, "c"), (4, "phi")):
                poner_celda(t, i, j, fmt(getattr(m, clave)), True)
            if i >= len(self.botones_color):
                b = QPushButton()
                b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
                b.clicked.connect(lambda _c=False, k=i: self._color_pulsado(k))
                t.setCellWidget(i, COL_COLOR, b)
                self.botones_color.append(b)
            b = self.botones_color[i]
            b.setText(m.color)
            b.setStyleSheet(f"QPushButton {{ background: {m.color}; color: #1d1d1f; border: 1px solid #8c8c8c; "
                            f"border-radius: 3px; padding: 1px 4px; }}")
        cab = t.horizontalHeader()
        for col, ancho in ((1, 50), (2, 50), (3, 84), (4, 46), (5, 86)):
            cab.setSectionResizeMode(col, QHeaderView.ResizeMode.Fixed)
            t.setColumnWidth(col, ancho)
        if fila_sel is not None and fila_sel < len(p.materiales):
            t.selectRow(fila_sel)

    def _llenar_estratos(self, p):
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
        for e, c in enumerate(self.combos_estrato):
            nombres = [m.nombre for m in p.materiales]
            if [c.itemText(k) for k in range(c.count())] != nombres:
                c.clear()
                c.addItems(nombres)
            if 0 <= p.asignacion[e] < len(nombres):
                c.setCurrentIndex(p.asignacion[e])
