"""Aspecto de la aplicación (Qt): hoja de estilo y ayudas de distribución."""

from __future__ import annotations

import re
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import (QFrame, QGridLayout, QGroupBox, QHBoxLayout, QLabel, QScrollArea, QSplitter,
                               QVBoxLayout, QWidget)

VERDE = "#08FE75"  # verde de la marca COTA CERO
VERDE_OSC = "#05B957"  # bordes y foco (el verde de marca es muy claro para líneas finas)
ICONOS = (Path(__file__).parent / "iconos").as_posix()
QSS = f"""
QCheckBox {{ spacing: 6px; }}
QCheckBox::indicator {{ width: 14px; height: 14px; border: 1px solid #999999; border-radius: 3px;
                       background: #ffffff; }}
QCheckBox::indicator:hover {{ border-color: {VERDE_OSC}; }}
QCheckBox::indicator:checked {{ background: {VERDE}; border-color: {VERDE_OSC}; image: url({ICONOS}/check_negro.svg); }}
QCheckBox::indicator:disabled {{ background: #f0f0f0; border-color: #cccccc; }}
QRadioButton {{ spacing: 5px; margin-right: 8px; }}
QComboBox::drop-down {{ border: none; width: 20px; }}
QComboBox::down-arrow {{ image: url({ICONOS}/flecha.svg); width: 10px; height: 6px; }}
QComboBox QAbstractItemView {{ background: #ffffff; border: 1px solid #cccccc; selection-background-color: #d4fbe6;
                               selection-color: #111; }}
QWidget {{ font-family: 'Segoe UI'; font-size: 9pt; color: #1d1d1f; }}
QMainWindow, QTabWidget::pane {{ background: #f4f4f4; }}
QTabWidget::pane {{ border: none; border-top: 1px solid #d6d6d6; }}
QTabBar::tab {{ background: #e9e9e9; color: #444444; padding: 7px 18px; margin-right: 2px;
                border-top-left-radius: 6px; border-top-right-radius: 6px; font-size: 9.5pt; }}
QTabBar::tab:selected {{ background: #ffffff; color: #000000; font-weight: 600; border-bottom: 3px solid {VERDE}; }}
QTabBar::tab:hover:!selected {{ background: #e0e0e0; }}
QGroupBox {{ background: #ffffff; border: 1px solid #dddddd; border-radius: 8px; margin-top: 14px;
             padding: 10px 8px 8px 8px; font-weight: 600; color: #2b2b2b; }}
QGroupBox::title {{ subcontrol-origin: margin; left: 10px; padding: 0 4px; }}
QGroupBox QLabel, QGroupBox QCheckBox, QGroupBox QRadioButton {{ font-weight: normal; }}
QLineEdit, QComboBox, QSpinBox {{ background: #ffffff; border: 1px solid #cccccc; border-radius: 4px;
                                  padding: 3px 6px; min-height: 18px; }}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{ border: 1px solid {VERDE_OSC}; }}
QLineEdit:disabled, QComboBox:disabled {{ background: #f0f0f0; color: #8c8c8c; }}
QPushButton {{ background: #ffffff; border: 1px solid #c8c8c8; border-radius: 5px; padding: 5px 12px; }}
QPushButton:hover {{ background: #ecfff4; border-color: {VERDE_OSC}; }}
QPushButton:pressed {{ background: #d2fbe4; }}
QPushButton:checked {{ background: {VERDE}; color: #000000; border: 1px solid {VERDE_OSC}; font-weight: 600; }}
QPushButton:disabled {{ color: #9b9b9b; background: #f2f2f2; border-color: #dddddd; }}
QPushButton[primario="true"] {{ background: {VERDE}; color: #000000; border: 1px solid {VERDE_OSC}; font-weight: 600; }}
QPushButton[primario="true"]:hover {{ background: #3DFF94; }}
QPushButton[primario="true"]:disabled {{ background: #c4f5d9; border-color: #c4f5d9; color: #6b8f7a; }}
QTreeWidget, QListWidget {{ background: #ffffff; border: 1px solid #d6d6d6; border-radius: 6px;
                            alternate-background-color: #fafafa; selection-background-color: #d4fbe6;
                            selection-color: #111; }}
QTableWidget {{ background: #ffffff; border: 1px solid #d6d6d6; border-radius: 6px; gridline-color: #e6e6e6;
                alternate-background-color: #fafafa; selection-background-color: #d4fbe6; selection-color: #111; }}
QTableWidget::item {{ padding: 1px 3px; }}
QHeaderView::section {{ background: #f1f1f1; border: none; border-right: 1px solid #dddddd;
                        border-bottom: 1px solid #d6d6d6; padding: 5px; font-weight: 600; color: #2b2b2b; }}
QTreeWidget::item {{ padding: 3px 2px; }}
QRadioButton::indicator {{ width: 13px; height: 13px; border-radius: 7px; border: 1px solid #999999;
                          background: #ffffff; }}
QRadioButton::indicator:checked {{ border: 4px solid {VERDE_OSC}; background: #ffffff; width: 7px; height: 7px; }}
QRadioButton::indicator:hover {{ border-color: {VERDE_OSC}; }}
QSplitter::handle {{ background: #e4e4e4; }}
QSplitter::handle:vertical {{ height: 5px; }}
QSplitter::handle:horizontal {{ width: 5px; }}
QScrollArea {{ border: none; background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: #c6c6c6; border-radius: 4px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: #ababab; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: #c6c6c6; border-radius: 4px; min-width: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0px; height: 0px; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
QMenuBar {{ background: #ffffff; border-bottom: 1px solid #e3e3e3; }}
QMenuBar::item:selected {{ background: #e6fdf0; }}
QMenu {{ background: #ffffff; border: 1px solid #d6d6d6; }}
QMenu::item:selected {{ background: #e6fdf0; color: #111; }}
QStatusBar {{ background: #ffffff; border-top: 1px solid #e3e3e3; color: #555; }}
QMessageBox, QDialog, QFileDialog {{ background: #ffffff; }}
QMessageBox QLabel {{ color: #1d1d1f; background: transparent; }}
QToolTip {{ background: #ffffff; color: #1d1d1f; border: 1px solid #cccccc; }}
"""


def paleta_clara() -> QPalette:
    """Paleta clara fija: los diálogos del sistema (avisos, guardar, abrir) no toman el modo oscuro de Windows."""
    p = QPalette()
    R = QPalette.ColorRole
    for rol, color in ((R.Window, "#f4f4f4"), (R.WindowText, "#1d1d1f"), (R.Base, "#ffffff"),
                       (R.AlternateBase, "#fafafa"), (R.Text, "#1d1d1f"), (R.Button, "#ffffff"),
                       (R.ButtonText, "#1d1d1f"), (R.ToolTipBase, "#ffffff"), (R.ToolTipText, "#1d1d1f"),
                       (R.PlaceholderText, "#8c8c8c"), (R.Highlight, "#d4fbe6"), (R.HighlightedText, "#111111"),
                       (R.Link, VERDE_OSC), (R.BrightText, "#ffffff")):
        p.setColor(rol, QColor(color))
    for rol in (R.WindowText, R.Text, R.ButtonText):
        p.setColor(QPalette.ColorGroup.Disabled, rol, QColor("#9b9b9b"))
    return p


def grupo(titulo: str) -> tuple[QGroupBox, QGridLayout]:
    g = QGroupBox(titulo)
    lay = QGridLayout(g)
    lay.setContentsMargins(8, 10, 8, 8)
    lay.setHorizontalSpacing(6)
    lay.setVerticalSpacing(4)
    return g, lay


def columna_izquierda(ancho: int = 370) -> tuple[QScrollArea, QVBoxLayout]:
    """Panel de datos a la izquierda, con desplazamiento vertical si no cabe."""
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setFixedWidth(ancho)
    area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    cont = QWidget()
    cont.setObjectName("columna")
    cont.setStyleSheet("QWidget#columna { background: transparent; }")
    lay = QVBoxLayout(cont)
    lay.setContentsMargins(8, 2, 10, 8)
    lay.setSpacing(4)
    area.setWidget(cont)
    return area, lay


def divisor(vertical: bool = True) -> QSplitter:
    s = QSplitter(Qt.Orientation.Vertical if vertical else Qt.Orientation.Horizontal)
    s.setChildrenCollapsible(False)
    return s


def repartir(s: QSplitter, *tamanos: int):
    """Tamaños iniciales de las partes de un divisor (px; se escalan al tamaño real de la ventana)."""
    for k, t in enumerate(tamanos):
        s.setStretchFactor(k, t)
    s.setSizes(list(tamanos))


def tarjeta(widget: QWidget) -> QFrame:
    """Marco blanco con borde redondeado para lienzos y cuadros de resultados."""
    f = QFrame()
    f.setObjectName("tarjeta")
    f.setStyleSheet("QFrame#tarjeta { background: #ffffff; border: 1px solid #dddddd; border-radius: 8px; }")
    lay = QVBoxLayout(f)
    lay.setContentsMargins(4, 4, 4, 4)
    lay.addWidget(widget)
    return f


def fila(*widgets, estirar: bool = False) -> QWidget:
    w = QWidget()
    lay = QHBoxLayout(w)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(6)
    for x in widgets:
        if x == "stretch":
            lay.addStretch(1)
        else:
            lay.addWidget(x)
    if estirar:
        lay.addStretch(1)
    return w


def subindices(texto: str) -> str:
    """Convierte K_ST, a_max, kh y kv de un texto en HTML con subíndices reales."""
    texto = re.sub(r"\b([kK])([hv])\b", r"\1<sub>\2</sub>", texto)
    return re.sub(r"([A-Za-z])_([A-Za-z0-9]+)", r"\1<sub>\2</sub>", texto)


def etiqueta(html: str) -> QLabel:
    """Etiqueta con texto enriquecido (subíndices con <sub>)."""
    lbl = QLabel(html)
    lbl.setTextFormat(Qt.TextFormat.RichText)
    return lbl


def nota(texto: str) -> QLabel:
    lbl = QLabel(texto)
    lbl.setWordWrap(len(texto) > 14)  # las unidades cortas (kgf/cm²) no se parten
    lbl.setStyleSheet("color:#6b6b6b; font-weight: normal;")
    return lbl
