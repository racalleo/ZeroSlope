"""Ayudas para tablas editables (Qt): crear, llenar celdas en el sitio y leer números."""

from __future__ import annotations

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QTextDocument
from PySide6.QtWidgets import (QAbstractItemView, QHeaderView, QStyle, QStyleOptionHeader, QTableWidget,
                               QTableWidgetItem)

from .. import unidades
from . import tema


def leer_numero(texto: str) -> float:
    """Convierte el texto de una celda o campo (acepta coma decimal) en número finito; ValueError en español."""
    try:
        v = float(str(texto).strip().replace(",", "."))
    except ValueError:
        raise ValueError(f"«{texto}» no es un número") from None
    if v != v or v in (float("inf"), float("-inf")):
        raise ValueError(f"«{texto}» no es un número finito")
    return v


class EncabezadoHtml(QHeaderView):
    """Encabezado horizontal que admite subíndices: los textos con "<" se pintan como HTML (p. ej. γ<sub>nat</sub>).

    Mantiene el estilo de `estilo.QSS` (fondo, bordes, negrita y color); los textos sin HTML se pintan como siempre.
    """

    def __init__(self, padre=None):
        super().__init__(Qt.Orientation.Horizontal, padre)

    def paintSection(self, painter, rect, indice):  # noqa: N802
        texto = self.model().headerData(indice, Qt.Orientation.Horizontal, Qt.ItemDataRole.DisplayRole)
        if not isinstance(texto, str) or "<" not in texto:
            super().paintSection(painter, rect, indice)
            return
        opt = QStyleOptionHeader()
        self.initStyleOptionForIndex(opt, indice)
        opt.rect = rect
        opt.text = ""
        painter.save()
        self.style().drawControl(QStyle.ControlElement.CE_Header, opt, painter, self)
        doc = QTextDocument()
        fuente = QFont(self.font())
        fuente.setWeight(QFont.Weight.DemiBold)
        doc.setDefaultFont(fuente)
        doc.setDocumentMargin(0)
        doc.setHtml(f'<span style="color:{tema.actual().texto}">{texto}</span>')
        ancho = doc.idealWidth()
        painter.translate(QPointF(rect.x() + max((rect.width() - ancho) / 2, 3),
                                  rect.y() + (rect.height() - doc.size().height()) / 2))
        doc.drawContents(painter)
        painter.restore()


def crear_tabla(columnas: tuple[str, ...], alto: int) -> QTableWidget:
    t = QTableWidget(0, len(columnas))
    t.setHorizontalHeader(EncabezadoHtml(t))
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
        it.setBackground(QBrush(QColor(tema.actual().celda_fija)))


def fmt(v: float) -> str:
    t = f"{v:.3f}".rstrip("0").rstrip(".")
    return "0" if t in ("-0", "") else t


def fmt_u(v: float, magnitud: str, sistema: str) -> str:
    """Valor interno (tonf, m) convertido al sistema elegido, para una celda o un campo de edición."""
    return fmt_dec(unidades.convertir(v, magnitud, sistema), unidades.decimales(magnitud, sistema))


def fmt_dec(v: float, dec: int) -> str:
    t = f"{v:.{dec}f}"
    if "." in t:
        t = t.rstrip("0").rstrip(".")
    return "0" if t in ("-0", "") else t


def leer_u(texto: str, actual_interno: float, magnitud: str, sistema: str) -> float:
    """Valor interno de lo escrito en un campo que muestra `sistema`.

    Si el texto es el mismo que se mostraba para `actual_interno`, devuelve ese valor sin tocarlo (así pasar por un
    campo no deriva el dato por el redondeo de la conversión)."""
    v = leer_numero(texto)
    if texto.strip().replace(",", ".") == fmt_u(actual_interno, magnitud, sistema):
        return actual_interno
    return unidades.convertir(v, magnitud, sistema, "a_interna")
