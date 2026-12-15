"""Definir > Materiales: la lista de la biblioteca y la ventana «Datos del material» (como en ETABS)."""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QIcon
from PySide6.QtWidgets import (QColorDialog, QComboBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QPushButton,
                               QTableWidget, QVBoxLayout)

from ... import unidades
from ...proyecto import MaterialDatos
from .. import estilo, tema, tramas
from ..tablas import crear_tabla, fmt, fmt_u, leer_numero, leer_u, poner_celda
from .base import DialogoDefinir

# (campo, etiqueta, magnitud o None)
CAMPOS_NUMERICOS = (("gamma_nat", "γ<sub>nat</sub>", "peso_unitario"), ("gamma_sat", "γ<sub>sat</sub>", "peso_unitario"),
                    ("c", "c'", "presion"), ("phi", "φ' (°)", None))
PALETA = ("#d9c27a", "#b08a6a", "#a8b58f", "#c9b79c", "#cf9c6e", "#9a9a8e")
NUEVO = (1.80, 1.90, 0.0, 30.0)                # γnat, γsat, c', φ' de un material nuevo (tonf, m)


def _titulo_campo(clave: str, etiqueta: str, magnitud, sistema: str) -> str:
    return etiqueta if magnitud is None else f"{etiqueta} ({unidades.etiqueta(magnitud, sistema)})"


class DialogoMaterial(DialogoDefinir):
    """Datos de un material. Se valida al aceptar: si algo está mal, se dice aquí y la ventana no se cierra."""

    transaccional = False            # escribe una sola vez, al aceptar (dentro del grupo de la ventana Materiales)
    TAMANO = (420, 330)

    def __init__(self, documento, parent=None, mensaje=None):
        super().__init__(documento, "Datos del material", parent, mensaje)
        self._elegir_color = self._dialogo_color          # se puede sustituir en las pruebas
        self.indice: int | None = None                    # None: material nuevo
        self._base = MaterialDatos("", *NUEVO, PALETA[0])
        self._color = PALETA[0]

        g, gl = estilo.grupo("Material")
        gl.addWidget(QLabel("Nombre"), 0, 0)
        self.campo_nombre = QLineEdit()
        gl.addWidget(self.campo_nombre, 0, 1)
        self.campos: dict[str, QLineEdit] = {}
        self.etiquetas: dict[str, QLabel] = {}
        for fila, (clave, etiqueta, _m) in enumerate(CAMPOS_NUMERICOS, start=1):
            lbl = estilo.etiqueta(etiqueta)
            gl.addWidget(lbl, fila, 0)
            e = QLineEdit()
            e.setAlignment(Qt.AlignmentFlag.AlignRight)
            gl.addWidget(e, fila, 1)
            self.campos[clave], self.etiquetas[clave] = e, lbl
        gl.addWidget(estilo.nota("c' y φ' son parámetros efectivos."), len(CAMPOS_NUMERICOS) + 1, 0, 1, 2)
        gl.setColumnStretch(1, 1)

        d, dl = estilo.grupo("Dibujo")
        dl.addWidget(QLabel("Color"), 0, 0)
        self.boton_color = QPushButton()
        self.boton_color.clicked.connect(self._color_pulsado)
        dl.addWidget(self.boton_color, 0, 1)
        dl.addWidget(QLabel("Trama"), 1, 0)
        self.combo_trama = QComboBox()
        for clave in tramas.TRAMAS:
            self.combo_trama.addItem(tramas.NOMBRES[clave], clave)
        self.combo_trama.currentIndexChanged.connect(lambda _i: self._pintar_muestra())
        dl.addWidget(self.combo_trama, 1, 1)
        self.muestra = QLabel()
        self.muestra.setFixedSize(150, 90)
        dl.addWidget(self.muestra, 2, 0, 1, 2, Qt.AlignmentFlag.AlignCenter)
        dl.setRowStretch(3, 1)

        fila = QHBoxLayout()
        fila.addWidget(g, 3)
        fila.addWidget(d, 2)
        self.cuerpo.addLayout(fila)
        self.boton_aceptar.setDefault(True)

    def preparar(self, indice: int | None = None, base: MaterialDatos | None = None) -> None:
        """Carga el material `indice` para modificarlo, o `base` (o los valores por defecto) para agregar uno."""
        p = self.documento.proyecto
        self.indice = indice
        if indice is not None:
            base = p.materiales[indice]
        elif base is None:
            n = len(p.materiales)
            base = MaterialDatos(f"Material {n + 1}", *NUEVO, PALETA[n % len(PALETA)])
        self._base = base
        self._color = base.color
        self.campo_nombre.setText(base.nombre)
        for clave, etiqueta, magnitud in CAMPOS_NUMERICOS:
            self.etiquetas[clave].setText(_titulo_campo(clave, etiqueta, magnitud, p.unidades))
            v = getattr(base, clave)
            self.campos[clave].setText(fmt(v) if magnitud is None else fmt_u(v, magnitud, p.unidades))
        self.combo_trama.setCurrentIndex(self.combo_trama.findData(base.trama))
        self.borrar_mensaje()
        self._pintar_muestra()

    def _dialogo_color(self, actual: str) -> str | None:
        c = QColorDialog.getColor(QColor(actual), self, "Color del material")
        return c.name() if c.isValid() else None

    def _color_pulsado(self):
        nuevo = self._elegir_color(self._color)
        if nuevo:
            self._color = nuevo
            self._pintar_muestra()

    def _pintar_muestra(self):
        trama = self.combo_trama.currentData() or "ninguna"
        self.muestra.setPixmap(tramas.muestra(self._color, trama, tema.actual(), 150, 90))
        self.boton_color.setText(self._color)

    def valores(self) -> dict:
        """Valores escritos, en unidades internas; ValueError en español si alguno no es un número."""
        p = self.documento.proyecto
        out = {"nombre": self.campo_nombre.text(), "color": self._color, "trama": self.combo_trama.currentData()}
        for clave, _e, magnitud in CAMPOS_NUMERICOS:
            texto = self.campos[clave].text()
            out[clave] = (leer_numero(texto) if magnitud is None
                          else leer_u(texto, getattr(self._base, clave), magnitud, p.unidades))
        return out

    def accept(self):
        try:
            v = self.valores()
            i = self.indice

            def aplicar(p):
                k = p.agregar_material(MaterialDatos(**{**vars(self._base), "nombre": "nuevo"})) if i is None else i
                for campo, valor in v.items():
                    p.modificar_material(k, campo, valor)

            self.documento.editar("Agregar material" if i is None else "Modificar material", aplicar)
        except ValueError as e:
            self.mensaje(str(e))
            return
        super().accept()


class DialogoMateriales(DialogoDefinir):
    """Biblioteca de materiales: Agregar, Copiar, Modificar (o doble clic) y Borrar."""

    TAMANO = (660, 380)
    COLUMNAS = ("Material", "γ<sub>nat</sub>", "γ<sub>sat</sub>", "c'", "φ' (°)", "Trama")

    def __init__(self, documento, parent=None, mensaje=None):
        super().__init__(documento, "Definir materiales", parent, mensaje)
        self._abrir_material = lambda d: d.exec()         # se puede sustituir en las pruebas
        self.dialogo_material = DialogoMaterial(documento, self, mensaje)

        self.tabla = crear_tabla(self.COLUMNAS, 200)
        self.tabla.setMaximumHeight(16777215)
        self.tabla.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tabla.setIconSize(QSize(28, 18))
        self.tabla.cellDoubleClicked.connect(lambda _f, _c: self.modificar())
        cab = self.tabla.horizontalHeader()
        cab.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col, ancho in ((1, 58), (2, 58), (3, 66), (4, 50), (5, 76)):
            cab.setSectionResizeMode(col, QHeaderView.ResizeMode.Fixed)
            self.tabla.setColumnWidth(col, ancho)

        botones = QVBoxLayout()
        self.botones: dict[str, QPushButton] = {}
        for clave, texto, fn in (("agregar", "Agregar...", self.agregar), ("copiar", "Copiar...", self.copiar),
                                 ("modificar", "Modificar...", self.modificar), ("borrar", "Borrar", self.borrar)):
            b = QPushButton(texto)
            b.clicked.connect(lambda _c=False, f=fn: f())
            botones.addWidget(b)
            self.botones[clave] = b
        botones.addStretch(1)

        fila = QHBoxLayout()
        fila.addWidget(self.tabla, 1)
        fila.addLayout(botones)
        self.cuerpo.addLayout(fila, 1)
        self.nota_unidades = estilo.nota("")
        self.cuerpo.addWidget(self.nota_unidades)

        documento.suscribir(self._refrescar)
        tema.suscribir(self._refrescar)
        self._refrescar()

    # ------------------------------------------------------------------ selección y acciones
    def fila_actual(self) -> int | None:
        filas = self.tabla.selectionModel().selectedRows()
        return filas[0].row() if filas else None

    def seleccionar(self, i: int) -> None:
        if 0 <= i < self.tabla.rowCount():
            self.tabla.selectRow(i)

    def _con_seleccion(self) -> int | None:
        i = self.fila_actual()
        if i is None:
            self.mensaje("Seleccione primero un material de la lista.")
        else:
            self.borrar_mensaje()
        return i

    def agregar(self):
        self.borrar_mensaje()
        antes = len(self.documento.proyecto.materiales)
        self.dialogo_material.preparar()
        self._abrir_material(self.dialogo_material)
        if len(self.documento.proyecto.materiales) > antes:
            self.seleccionar(antes)

    def copiar(self):
        i = self._con_seleccion()
        if i is None:
            return
        m = self.documento.proyecto.materiales[i]
        antes = len(self.documento.proyecto.materiales)
        self.dialogo_material.preparar(base=MaterialDatos(**{**vars(m), "nombre": f"{m.nombre} (copia)"}))
        self._abrir_material(self.dialogo_material)
        if len(self.documento.proyecto.materiales) > antes:
            self.seleccionar(antes)

    def modificar(self):
        i = self._con_seleccion()
        if i is None:
            return
        self.dialogo_material.preparar(i)
        self._abrir_material(self.dialogo_material)

    def borrar(self):
        i = self._con_seleccion()
        if i is None:
            return
        try:
            self.documento.editar("Borrar material", lambda p: p.borrar_material(i))
        except ValueError as e:
            self.mensaje(str(e))

    # ------------------------------------------------------------------ refresco
    def _refrescar(self):
        p = self.documento.proyecto
        t = self.tabla
        fila_sel = self.fila_actual()
        sis = p.unidades
        t.setHorizontalHeaderLabels(list(self.COLUMNAS))
        self.nota_unidades.setText(f"γ en {unidades.etiqueta('peso_unitario', sis)}; c' en "
                                   f"{unidades.etiqueta('presion', sis)}. c' y φ' son parámetros efectivos.")
        t.setRowCount(len(p.materiales))
        for i, m in enumerate(p.materiales):
            textos = [m.nombre]
            for clave, _e, magnitud in CAMPOS_NUMERICOS:
                v = getattr(m, clave)
                textos.append(fmt(v) if magnitud is None else fmt_u(v, magnitud, sis))
            textos.append(tramas.NOMBRES[m.trama])
            for j, texto in enumerate(textos):
                poner_celda(t, i, j, texto, False)
                it = t.item(i, j)
                it.setBackground(self.tabla.palette().base())
                al = Qt.AlignmentFlag.AlignLeft if j in (0, 5) else Qt.AlignmentFlag.AlignRight
                it.setTextAlignment(al | Qt.AlignmentFlag.AlignVCenter)
            t.item(i, 0).setIcon(QIcon(tramas.muestra(m.color, m.trama, tema.actual())))
        if fila_sel is not None and fila_sel < len(p.materiales):
            t.selectRow(fila_sel)
