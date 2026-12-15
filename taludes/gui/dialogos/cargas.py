"""Definir > Cargas: tablas de cargas puntuales y distribuidas."""

from __future__ import annotations

from PySide6.QtWidgets import QHBoxLayout, QPushButton, QTableWidgetItem

from ... import unidades
from .. import estilo
from ..tablas import crear_tabla, fmt, fmt_u, leer_numero, leer_u, poner_celda
from .base import DialogoDefinir

# (campo, encabezado con {fuerza}/{presion} según el sistema de unidades, magnitud o None)
CAMPOS_PUNTUAL = (("x", "x (m)", None), ("P", "P ({fuerza})", "fuerza"), ("factor", "Factor", None))
CAMPOS_DISTRIBUIDA = (("x_ini", "x ini (m)", None), ("x_fin", "x fin (m)", None), ("q", "q ({presion})", "presion"),
                      ("factor", "Factor", None))


def encabezados(campos, sistema: str) -> list[str]:
    et = unidades.etiquetas(sistema)
    return [t.format_map(et) for _, t, _m in campos]


class DialogoCargas(DialogoDefinir):
    TAMANO = (560, 440)

    def __init__(self, documento, parent=None, mensaje=None):
        super().__init__(documento, "Definir cargas", parent, mensaje)
        self._refrescando = False
        for tipo, titulo, campos in (("puntual", "Cargas puntuales", CAMPOS_PUNTUAL),
                                     ("distribuida", "Cargas distribuidas", CAMPOS_DISTRIBUIDA)):
            g, gl = estilo.grupo(titulo)
            tabla = crear_tabla(tuple(encabezados(campos, "tonf")), 100)
            tabla.setMaximumHeight(16777215)
            tabla.itemChanged.connect(lambda it, t=tipo: self._celda_carga(t, it))
            gl.addWidget(tabla, 0, 0)
            fila = QHBoxLayout()
            b1, b2 = QPushButton("Agregar"), QPushButton("Borrar")
            b1.clicked.connect(lambda _c=False, t=tipo: self.agregar_carga(t))
            b2.clicked.connect(lambda _c=False, t=tipo: self.borrar_carga(t))
            fila.addWidget(b1)
            fila.addWidget(b2)
            fila.addStretch(1)
            gl.addLayout(fila, 1, 0)
            self.cuerpo.addWidget(g, 1)
            if tipo == "puntual":
                self.tabla_puntuales = tabla
            else:
                self.tabla_distribuidas = tabla
        self.cuerpo.addWidget(estilo.nota("Cargas de servicio por metro de profundidad. También se colocan y se "
                                          "arrastran en el dibujo."))
        documento.suscribir(self._refrescar)
        self._refrescar()

    def _tabla(self, tipo: str):
        return self.tabla_puntuales if tipo == "puntual" else self.tabla_distribuidas

    def seleccionar(self, carga) -> None:
        """Marca la fila de la carga elegida en el dibujo: ("puntual" | "distribuida", i)."""
        tipo, i = carga
        self._tabla("distribuida" if tipo == "puntual" else "puntual").clearSelection()
        self._tabla(tipo).selectRow(i)

    def _editar(self, descripcion: str, fn) -> None:
        try:
            self.documento.editar(descripcion, fn)
        except ValueError as e:
            self.mensaje(str(e))
            self._refrescar()                       # la celda vuelve a su valor
        else:
            self.borrar_mensaje()

    def _celda_carga(self, tipo: str, item: QTableWidgetItem):
        if self._refrescando:
            return
        p = self.documento.proyecto
        campos = CAMPOS_PUNTUAL if tipo == "puntual" else CAMPOS_DISTRIBUIDA
        i, (campo, _t, magnitud) = item.row(), campos[item.column()]
        lista = p.cargas_puntuales if tipo == "puntual" else p.cargas_distribuidas
        try:
            if magnitud is None or i >= len(lista):
                v = leer_numero(item.text())
            else:
                v = leer_u(item.text(), lista[i][campo], magnitud, p.unidades)
        except ValueError as e:
            self.mensaje(str(e))
            self._refrescar()
            return
        self._editar("Editar carga", lambda q: q.modificar_carga(tipo, i, campo, v))

    def agregar_carga(self, tipo: str):
        sup = self.documento.proyecto.superficie
        x0, x1 = sup[0][0], sup[-1][0]
        if tipo == "puntual":
            self._editar("Agregar carga puntual",
                         lambda p: p.agregar_carga_puntual(round((x0 + x1) / 2, 3), 10.0))
        else:
            a, b = round(x0 + 0.25 * (x1 - x0), 3), round(x0 + 0.5 * (x1 - x0), 3)
            self._editar("Agregar carga distribuida", lambda p: p.agregar_carga_distribuida(a, b, 5.0))

    def borrar_carga(self, tipo: str):
        filas = self._tabla(tipo).selectionModel().selectedRows()
        if not filas:
            self.mensaje("Seleccione primero una fila de la tabla de cargas.")
            return
        i = filas[0].row()
        if tipo == "puntual":
            self._editar("Borrar carga", lambda p: p.borrar_carga_puntual(i))
        else:
            self._editar("Borrar carga", lambda p: p.borrar_carga_distribuida(i))

    def _refrescar(self):
        if self._refrescando:
            return
        self._refrescando = True
        try:
            p = self.documento.proyecto
            for tabla, datos, campos in ((self.tabla_puntuales, p.cargas_puntuales, CAMPOS_PUNTUAL),
                                         (self.tabla_distribuidas, p.cargas_distribuidas, CAMPOS_DISTRIBUIDA)):
                sel = tabla.selectionModel().selectedRows()
                fila = sel[0].row() if sel else None
                tabla.setHorizontalHeaderLabels(encabezados(campos, p.unidades))
                tabla.setRowCount(len(datos))
                for i, c in enumerate(datos):
                    for j, (clave, _, magnitud) in enumerate(campos):
                        texto = fmt(c[clave]) if magnitud is None else fmt_u(c[clave], magnitud, p.unidades)
                        poner_celda(tabla, i, j, texto, True)
                if fila is not None and fila < len(datos):
                    tabla.selectRow(fila)
        finally:
            self._refrescando = False
