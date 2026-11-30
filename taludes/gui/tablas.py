"""Ayudas para tablas editables (Qt): crear, llenar celdas en el sitio y leer números."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QTableWidget, QTableWidgetItem

GRIS = QBrush(QColor("#ececec"))


def leer_numero(texto: str) -> float:
    """Convierte el texto de una celda o campo (acepta coma decimal) en número finito; ValueError en español."""
    try:
        v = float(str(texto).strip().replace(",", "."))
    except ValueError:
        raise ValueError(f"«{texto}» no es un número") from None
    if v != v or v in (float("inf"), float("-inf")):
        raise ValueError(f"«{texto}» no es un número finito")
    return v


def crear_tabla(columnas: tuple[str, ...], alto: int) -> QTableWidget:
    t = QTableWidget(0, len(columnas))
    t.setHorizontalHeaderLabels(list(columnas))
    t.verticalHeader().setVisible(False)
    t.verticalHeader().setDefaultSectionSize(24)
    t.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    t.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    t.setAlternatingRowColors(True)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    t.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    t.setMinimumHeight(alto)
    t.setMaximumHeight(alto + 40)
    return t


def poner_celda(t: QTableWidget, i: int, j: int, texto: str, editable: bool) -> None:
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


def fmt(v: float) -> str:
    t = f"{v:.3f}".rstrip("0").rstrip(".")
    return "0" if t in ("-0", "") else t
