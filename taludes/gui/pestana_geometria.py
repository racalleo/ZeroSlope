"""Pestaña Geometría: tablas de coordenadas y cargas a la izquierda, lienzo de dibujo a la derecha."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QHBoxLayout, QLabel, QLineEdit, QPushButton,
                               QTableWidget, QTableWidgetItem, QWidget)

from . import estilo
from .lienzo_talud import EditorTalud

GRIS = QBrush(QColor("#ececec"))
CAMPOS_PUNTUAL = (("x", "x (m)"), ("P", "P (tonf/m)"), ("factor", "Factor"))
CAMPOS_DISTRIBUIDA = (("x_ini", "x ini (m)"), ("x_fin", "x fin (m)"), ("q", "q (tonf/m²)"), ("factor", "Factor"))


def leer_numero(texto: str) -> float:
    """Convierte el texto de una celda o campo (acepta coma decimal) en número finito; ValueError en español."""
    try:
        v = float(str(texto).strip().replace(",", "."))
    except ValueError:
        raise ValueError(f"«{texto}» no es un número") from None
    if v != v or v in (float("inf"), float("-inf")):
        raise ValueError(f"«{texto}» no es un número finito")
    return v


def _tabla(columnas: tuple[str, ...], alto: int) -> QTableWidget:
    t = QTableWidget(0, len(columnas))
    t.setHorizontalHeaderLabels(list(columnas))
    t.verticalHeader().setVisible(False)
    t.verticalHeader().setDefaultSectionSize(24)
    t.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    t.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    t.setAlternatingRowColors(True)
    t.horizontalHeader().setStretchLastSection(True)
    t.setMinimumHeight(alto)
    t.setMaximumHeight(alto + 40)
    return t


def _poner_celda(t: QTableWidget, i: int, j: int, texto: str, editable: bool) -> None:
    """Actualiza la celda en el sitio (no la reemplaza: así es seguro llamarlo desde la señal itemChanged)."""
    it = t.item(i, j)
    if it is None:
        it = QTableWidgetItem(texto)
        it.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        t.setItem(i, j, it)
    elif it.text() != texto:
        it.setText(texto)
    if editable:
        it.setFlags(it.flags() | Qt.ItemFlag.ItemIsEditable)
        it.setBackground(QBrush())
    else:
        it.setFlags(it.flags() & ~Qt.ItemFlag.ItemIsEditable)
        it.setBackground(GRIS)


def _fmt(v: float) -> str:
    t = f"{v:.3f}".rstrip("0").rstrip(".")
    return "0" if t in ("-0", "") else t


class PestanaGeometria(QWidget):
    def __init__(self, documento, mensaje):
        super().__init__()
        self.documento = documento
        self.mensaje = mensaje
        self._refrescando = False
        self.ref_actual: tuple = ("superficie",)

        raiz = QHBoxLayout(self)
        raiz.setContentsMargins(6, 6, 6, 6)
        izq, lay = estilo.columna_izquierda(420)
        raiz.addWidget(izq)

        # ---- Línea
        g, gl = estilo.grupo("Línea")
        self.combo_linea = QComboBox()
        self.combo_linea.activated.connect(self._linea_elegida)
        gl.addWidget(self.combo_linea, 0, 0, 1, 2)
        self.btn_agregar = QPushButton("Agregar punto")
        self.btn_insertar = QPushButton("Insertar antes")
        self.btn_borrar_punto = QPushButton("Borrar punto")
        self.btn_borrar_linea = QPushButton("Borrar línea")
        self.btn_agregar.clicked.connect(self.agregar_punto)
        self.btn_insertar.clicked.connect(self.insertar_antes)
        self.btn_borrar_punto.clicked.connect(self.borrar_punto)
        self.btn_borrar_linea.clicked.connect(self.borrar_linea)
        gl.addWidget(self.btn_agregar, 1, 0)
        gl.addWidget(self.btn_insertar, 1, 1)
        gl.addWidget(self.btn_borrar_punto, 2, 0)
        gl.addWidget(self.btn_borrar_linea, 2, 1)
        lay.addWidget(g)

        # ---- Tabla de puntos
        self.tabla_puntos = _tabla(("#", "x (m)", "y (m)"), 190)
        self.tabla_puntos.setColumnWidth(0, 40)
        self.tabla_puntos.itemChanged.connect(self._celda_punto)
        self.tabla_puntos.itemSelectionChanged.connect(self._fila_elegida)
        lay.addWidget(self.tabla_puntos)

        # ---- Modelo
        g, gl = estilo.grupo("Modelo")
        gl.addWidget(QLabel("y_fondo (m)"), 0, 0)
        self.campo_y_fondo = QLineEdit()
        self.campo_y_fondo.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.campo_y_fondo.editingFinished.connect(self._y_fondo)
        gl.addWidget(self.campo_y_fondo, 0, 1)
        gl.addWidget(QLabel("γ_w (tonf/m³)"), 1, 0)
        self.campo_gamma_w = QLineEdit()
        self.campo_gamma_w.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.campo_gamma_w.editingFinished.connect(self._gamma_w)
        gl.addWidget(self.campo_gamma_w, 1, 1)
        gl.setColumnStretch(1, 1)
        lay.addWidget(g)

        # ---- Cargas
        g, gl = estilo.grupo("Cargas")
        gl.addWidget(QLabel("Puntuales"), 0, 0, 1, 2)
        self.tabla_puntuales = _tabla(tuple(t for _, t in CAMPOS_PUNTUAL), 80)
        self.tabla_puntuales.itemChanged.connect(lambda it: self._celda_carga("puntual", it))
        gl.addWidget(self.tabla_puntuales, 1, 0, 1, 2)
        b1, b2 = QPushButton("Agregar"), QPushButton("Borrar")
        b1.clicked.connect(lambda: self.agregar_carga("puntual"))
        b2.clicked.connect(lambda: self.borrar_carga("puntual"))
        gl.addWidget(b1, 2, 0)
        gl.addWidget(b2, 2, 1)
        gl.addWidget(QLabel("Distribuidas"), 3, 0, 1, 2)
        self.tabla_distribuidas = _tabla(tuple(t for _, t in CAMPOS_DISTRIBUIDA), 80)
        self.tabla_distribuidas.itemChanged.connect(lambda it: self._celda_carga("distribuida", it))
        gl.addWidget(self.tabla_distribuidas, 4, 0, 1, 2)
        b3, b4 = QPushButton("Agregar"), QPushButton("Borrar")
        b3.clicked.connect(lambda: self.agregar_carga("distribuida"))
        b4.clicked.connect(lambda: self.borrar_carga("distribuida"))
        gl.addWidget(b3, 5, 0)
        gl.addWidget(b4, 5, 1)
        lay.addWidget(g)
        lay.addStretch(1)

        # ---- Lienzo
        self.editor = EditorTalud(documento, mensaje)
        self.lienzo = self.editor.lienzo
        self.lienzo.al_seleccionar = self._seleccion_del_lienzo
        self.lienzo.al_seleccionar_carga = self._carga_del_lienzo
        raiz.addWidget(estilo.tarjeta(self.editor), 1)

        documento.suscribir(self._refrescar)
        self._refrescar()

    # ------------------------------------------------------------------ utilidades
    @property
    def _proyecto(self):
        return self.documento.proyecto

    def _editar(self, descripcion: str, fn, fusionar: bool = False) -> bool:
        try:
            self.documento.editar(descripcion, fn, fusionar=fusionar)
        except ValueError as e:
            self.mensaje(str(e))
            self._refrescar()          # la celda o el campo vuelve a su valor
            return False
        return True

    def _linea_viva(self):
        try:
            return self._proyecto.linea(self.ref_actual)
        except ValueError:
            return None

    def _fila_actual(self) -> int | None:
        filas = self.tabla_puntos.selectionModel().selectedRows()
        return filas[0].row() if filas else None

    # ------------------------------------------------------------------ línea elegida
    def _entradas_combo(self) -> list[tuple[str, tuple]]:
        p = self._proyecto
        res = [("Superficie", ("superficie",))]
        res += [(f"Contacto {k + 1}", ("contacto", k)) for k in range(len(p.contactos))]
        res.append(("Nivel freático" if p.nivel_freatico is not None else "Nivel freático (ninguno)", ("freatico",)))
        return res

    def _linea_elegida(self, _i=None):
        ref = self.combo_linea.currentData()
        self.ref_actual = tuple(ref)
        self._refrescar_tabla_puntos()
        self.lienzo.seleccionar(ref=self.ref_actual, notificar=False)

    def _seleccion_del_lienzo(self, ref, punto):
        """El usuario seleccionó una línea o un vértice en el dibujo."""
        if ref is None:
            return
        self.ref_actual = tuple(ref)
        self._refrescar()
        if punto is not None:
            self._refrescando = True
            try:
                self.tabla_puntos.selectRow(punto)
            finally:
                self._refrescando = False

    def _carga_del_lienzo(self, carga):
        tipo, i = carga
        tabla = self.tabla_puntuales if tipo == "puntual" else self.tabla_distribuidas
        otra = self.tabla_distribuidas if tipo == "puntual" else self.tabla_puntuales
        otra.clearSelection()
        tabla.selectRow(i)

    def _fila_elegida(self):
        if self._refrescando:
            return
        i = self._fila_actual()
        if i is not None:
            self.lienzo.seleccionar(ref=self.ref_actual, punto=i, notificar=False)

    # ------------------------------------------------------------------ edición de puntos
    def _celda_punto(self, item: QTableWidgetItem):
        if self._refrescando or item.column() == 0:
            return
        i = item.row()
        try:
            x = leer_numero(self.tabla_puntos.item(i, 1).text())
            y = leer_numero(self.tabla_puntos.item(i, 2).text())
        except ValueError as e:
            self.mensaje(str(e))
            self._refrescar()
            return
        ref = self.ref_actual
        self._editar("Mover punto", lambda p: p.mover_punto(ref, i, x, y))

    def _punto_medio(self, i: int) -> tuple[float, float]:
        L = self._linea_viva()
        (x0, y0), (x1, y1) = L[i], L[i + 1]
        return round((x0 + x1) / 2, 3), round((y0 + y1) / 2, 3)

    def agregar_punto(self):
        """Agrega un punto en el punto medio del segmento que sigue a la fila seleccionada."""
        L = self._linea_viva()
        if self.ref_actual == ("freatico",) and self._proyecto.nivel_freatico is None:
            ys = [y for _, y in self._proyecto.superficie]
            y = round((min(ys) + max(ys)) / 2, 3)
            x0, x1 = self._proyecto.superficie[0][0], self._proyecto.superficie[-1][0]
            self._editar("Crear nivel freático", lambda p: p.poner_freatico([[x0, y], [x1, y]]))
            return
        if L is None:
            return
        i = self._fila_actual()
        i = 0 if i is None else i
        if i >= len(L) - 1:
            self.mensaje("Seleccione un punto que no sea el último: el nuevo punto va entre éste y el siguiente.")
            return
        x, y = self._punto_medio(i)
        ref = self.ref_actual
        if self._editar("Insertar punto", lambda p: p.insertar_punto(ref, i + 1, x, y)):
            self._seleccionar_fila(i + 1)

    def insertar_antes(self):
        L = self._linea_viva()
        i = self._fila_actual()
        if L is None:
            return
        if i is None:
            self.mensaje("Seleccione primero una fila de la tabla.")
            return
        if i == 0:
            self.mensaje("No se puede insertar antes del primer punto: el ancho lo fija la superficie.")
            return
        x, y = self._punto_medio(i - 1)
        ref = self.ref_actual
        if self._editar("Insertar punto", lambda p: p.insertar_punto(ref, i, x, y)):
            self._seleccionar_fila(i)

    def borrar_punto(self):
        i = self._fila_actual()
        if i is None:
            self.mensaje("Seleccione primero una fila de la tabla.")
            return
        ref = self.ref_actual
        if self._editar("Borrar punto", lambda p: p.borrar_punto(ref, i)):
            self._seleccionar_fila(min(i, len(self._linea_viva()) - 1))

    def borrar_linea(self):
        ref = self.ref_actual
        if ref[0] == "superficie":
            self.mensaje("La superficie no se puede borrar; redibújela con la herramienta Superficie.")
            return
        if ref[0] == "contacto":
            k = ref[1]
            ok = self._editar("Borrar contacto", lambda p: p.borrar_contacto(k))
        else:
            ok = self._editar("Borrar nivel freático", lambda p: p.poner_freatico(None))
        if ok:
            self.ref_actual = ("superficie",)
            self._refrescar()
            self.lienzo.seleccionar(ref=self.ref_actual, notificar=False)

    def _seleccionar_fila(self, i: int):
        self._refrescando = True
        try:
            self.tabla_puntos.selectRow(i)
        finally:
            self._refrescando = False
        self.lienzo.seleccionar(ref=self.ref_actual, punto=i, notificar=False)

    # ------------------------------------------------------------------ modelo
    def _y_fondo(self):
        if self._refrescando:
            return
        try:
            v = leer_numero(self.campo_y_fondo.text())
        except ValueError as e:
            self.mensaje(str(e))
            self._refrescar()
            return
        if v != self._proyecto.y_fondo:
            self._editar("Cambiar y_fondo", lambda p: p.poner_y_fondo(v))
        else:
            self._refrescar()

    def _gamma_w(self):
        if self._refrescando:
            return
        try:
            v = leer_numero(self.campo_gamma_w.text())
        except ValueError as e:
            self.mensaje(str(e))
            self._refrescar()
            return
        if v != self._proyecto.gamma_w:
            self._editar("Cambiar γ_w", lambda p: p.poner_gamma_w(v))
        else:
            self._refrescar()

    # ------------------------------------------------------------------ cargas
    def _celda_carga(self, tipo: str, item: QTableWidgetItem):
        if self._refrescando:
            return
        campos = CAMPOS_PUNTUAL if tipo == "puntual" else CAMPOS_DISTRIBUIDA
        i, campo = item.row(), campos[item.column()][0]
        try:
            v = leer_numero(item.text())
        except ValueError as e:
            self.mensaje(str(e))
            self._refrescar()
            return
        self._editar("Editar carga", lambda p: p.modificar_carga(tipo, i, campo, v))

    def agregar_carga(self, tipo: str):
        sup = self._proyecto.superficie
        x0, x1 = sup[0][0], sup[-1][0]
        if tipo == "puntual":
            self._editar("Agregar carga puntual",
                         lambda p: p.agregar_carga_puntual(round((x0 + x1) / 2, 3), 10.0))
        else:
            a, b = round(x0 + 0.25 * (x1 - x0), 3), round(x0 + 0.5 * (x1 - x0), 3)
            self._editar("Agregar carga distribuida", lambda p: p.agregar_carga_distribuida(a, b, 5.0))

    def borrar_carga(self, tipo: str):
        tabla = self.tabla_puntuales if tipo == "puntual" else self.tabla_distribuidas
        filas = tabla.selectionModel().selectedRows()
        if not filas:
            self.mensaje("Seleccione primero una fila de la tabla de cargas.")
            return
        i = filas[0].row()
        if tipo == "puntual":
            self._editar("Borrar carga", lambda p: p.borrar_carga_puntual(i))
        else:
            self._editar("Borrar carga", lambda p: p.borrar_carga_distribuida(i))

    # ------------------------------------------------------------------ refresco (sin disparar ediciones)
    def _refrescar(self):
        if self._refrescando:
            return
        self._refrescando = True
        try:
            p = self._proyecto
            entradas = self._entradas_combo()
            if self.ref_actual not in [r for _, r in entradas]:
                self.ref_actual = ("superficie",)
            self.combo_linea.clear()
            for texto, ref in entradas:
                self.combo_linea.addItem(texto, ref)
            self.combo_linea.setCurrentIndex([r for _, r in entradas].index(self.ref_actual))
            self._llenar_tabla_puntos()
            self._llenar_cargas()
            self.campo_y_fondo.setText(_fmt(p.y_fondo))
            self.campo_gamma_w.setText(_fmt(p.gamma_w))
            lineas = self.ref_actual != ("freatico",) or p.nivel_freatico is not None
            self.btn_borrar_linea.setEnabled(self.ref_actual[0] != "superficie" and lineas)
            self.btn_borrar_punto.setEnabled(lineas)
            self.btn_insertar.setEnabled(lineas)
        finally:
            self._refrescando = False

    def _refrescar_tabla_puntos(self):
        self._refrescando = True
        try:
            self._llenar_tabla_puntos()
        finally:
            self._refrescando = False

    def _llenar_tabla_puntos(self):
        L = self._linea_viva() or []
        fila_sel = self._fila_actual()
        t = self.tabla_puntos
        t.setRowCount(len(L))
        extremos_fijos = self.ref_actual[0] != "superficie"
        for i, (x, y) in enumerate(L):
            _poner_celda(t, i, 0, str(i + 1), False)
            _poner_celda(t, i, 1, _fmt(x), not (extremos_fijos and i in (0, len(L) - 1)))
            _poner_celda(t, i, 2, _fmt(y), True)
        if fila_sel is not None and fila_sel < len(L):
            t.selectRow(fila_sel)

    def _llenar_cargas(self):
        for tabla, datos, campos in ((self.tabla_puntuales, self._proyecto.cargas_puntuales, CAMPOS_PUNTUAL),
                                     (self.tabla_distribuidas, self._proyecto.cargas_distribuidas,
                                      CAMPOS_DISTRIBUIDA)):
            sel = tabla.selectionModel().selectedRows()
            fila = sel[0].row() if sel else None
            tabla.setRowCount(len(datos))
            for i, c in enumerate(datos):
                for j, (clave, _) in enumerate(campos):
                    _poner_celda(tabla, i, j, _fmt(c[clave]), True)
            if fila is not None and fila < len(datos):
                tabla.selectRow(fila)
