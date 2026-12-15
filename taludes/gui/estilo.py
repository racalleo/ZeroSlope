"""Aspecto de la aplicación (Qt): hoja de estilo y ayudas de distribución."""

from __future__ import annotations

import re
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import (QFrame, QGridLayout, QGroupBox, QHBoxLayout, QLabel, QScrollArea, QSplitter,
                               QVBoxLayout, QWidget)

from . import tema
from .tema import Tema

VERDE = tema.VERDE            # verde de la marca COTA CERO
VERDE_OSC = tema.VERDE_OSC    # bordes y foco (el verde de marca es muy claro para líneas finas)
ICONOS = (Path(__file__).parent / "iconos").as_posix()


def hoja_estilo(t: Tema) -> str:
    """Hoja de estilo de toda la aplicación para el tema `t` (los colores no se escriben en ninguna otra parte)."""
    return f"""
QCheckBox {{ spacing: 6px; }}
QCheckBox::indicator {{ width: 14px; height: 14px; border: 1px solid {t.check_borde}; border-radius: 3px;
                       background: {t.campo}; }}
QCheckBox::indicator:hover {{ border-color: {VERDE_OSC}; }}
QCheckBox::indicator:checked {{ background: {VERDE}; border-color: {VERDE_OSC}; image: url({ICONOS}/check_negro.svg); }}
QCheckBox::indicator:disabled {{ background: {t.campo_deshab}; border-color: {t.borde}; }}
QRadioButton {{ spacing: 5px; margin-right: 8px; }}
QComboBox::drop-down {{ border: none; width: 20px; }}
QComboBox::down-arrow {{ image: url({ICONOS}/{t.icono_flecha}); width: 10px; height: 6px; }}
QComboBox QAbstractItemView {{ background: {t.campo}; border: 1px solid {t.borde}; color: {t.texto};
                               selection-background-color: {t.seleccion}; selection-color: {t.seleccion_texto}; }}
QWidget {{ font-family: 'Segoe UI'; font-size: 9pt; color: {t.texto}; }}
QMainWindow, QTabWidget::pane {{ background: {t.ventana}; }}
QTabWidget::pane {{ border: none; border-top: 1px solid {t.borde}; }}
QTabBar::tab {{ background: {t.pestana}; color: {t.pestana_texto}; padding: 7px 18px; margin-right: 2px;
                border-top-left-radius: 6px; border-top-right-radius: 6px; font-size: 9.5pt; }}
QTabBar::tab:selected {{ background: {t.pestana_activa}; color: {t.texto}; font-weight: 600;
                         border-bottom: 3px solid {VERDE}; }}
QTabBar::tab:hover:!selected {{ background: {t.pestana_hover}; }}
QTabBar::tab:disabled {{ color: {t.texto_deshab}; }}
QGroupBox {{ background: transparent; border: none; border-top: 1px solid {t.borde}; margin-top: 16px;
             padding: 6px 0 0 0; font-weight: 600; color: {t.texto}; }}
QGroupBox::title {{ subcontrol-origin: margin; left: 0px; padding: 0 4px 0 0; }}
QGroupBox QLabel, QGroupBox QCheckBox, QGroupBox QRadioButton {{ font-weight: normal; }}
QLineEdit, QComboBox, QSpinBox {{ background: {t.campo}; border: 1px solid {t.borde}; border-radius: 4px;
                                  padding: 3px 6px; min-height: 18px; }}
QStatusBar QLineEdit {{ padding: 0 4px; min-height: 16px; }}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{ border: 1px solid {VERDE_OSC}; }}
QLineEdit:disabled, QComboBox:disabled {{ background: {t.campo_deshab}; color: {t.texto_deshab}; }}
QPushButton {{ background: {t.tarjeta}; border: 1px solid {t.borde}; border-radius: 4px; padding: 4px 12px;
               min-height: 16px; }}
QPushButton:hover {{ background: {t.boton_hover}; border-color: {VERDE_OSC}; }}
QPushButton:pressed {{ background: {t.boton_presionado}; }}
QPushButton:checked {{ background: {VERDE}; color: #000000; border: 1px solid {VERDE_OSC}; font-weight: 600; }}
QPushButton:disabled {{ color: {t.texto_deshab}; background: {t.campo_deshab}; border-color: {t.borde_suave}; }}
QPushButton[primario="true"] {{ background: {VERDE}; color: #000000; border: 1px solid {VERDE_OSC}; font-weight: 600; }}
QPushButton[primario="true"]:hover {{ background: #3DFF94; }}
QPushButton[primario="true"]:disabled {{ background: {t.boton_presionado}; border-color: {t.boton_presionado};
                                         color: {t.texto_deshab}; }}
QPushButton#estado_unidades {{ border: none; border-left: 1px solid {t.borde}; border-radius: 0; padding: 2px 12px;
                               background: transparent; font-weight: 600; }}
QPushButton#estado_unidades:hover {{ background: {t.boton_hover}; }}
QTreeWidget, QListWidget {{ background: {t.campo}; border: 1px solid {t.borde}; border-radius: 6px;
                            alternate-background-color: {t.alterna}; selection-background-color: {t.seleccion};
                            selection-color: {t.seleccion_texto}; }}
QTableWidget {{ background: {t.campo}; border: 1px solid {t.borde}; border-radius: 6px;
                gridline-color: {t.borde_suave}; alternate-background-color: {t.alterna};
                selection-background-color: {t.seleccion}; selection-color: {t.seleccion_texto}; }}
QTableWidget::item {{ padding: 1px 3px; }}
QHeaderView::section {{ background: {t.encabezado}; border: none; border-right: 1px solid {t.borde};
                        border-bottom: 1px solid {t.borde}; padding: 5px; font-weight: 600; color: {t.texto}; }}
QTreeWidget::item {{ padding: 2px 2px; }}
QToolBar {{ background: {t.tarjeta}; border: none; border-bottom: 1px solid {t.borde_suave}; spacing: 2px;
            padding: 3px 6px; }}
QToolBar#barra_dibujo {{ border-bottom: none; border-right: 1px solid {t.borde_suave}; padding: 6px 3px; }}
QToolBar::separator:horizontal {{ width: 1px; background: {t.borde}; margin: 4px 4px; }}
QToolBar::separator:vertical {{ height: 1px; background: {t.borde}; margin: 4px 4px; }}
QToolButton {{ background: transparent; border: 1px solid transparent; border-radius: 4px; padding: 0px;
               min-width: 28px; min-height: 28px; }}
QToolButton:hover {{ background: {t.boton_hover}; border-color: {VERDE_OSC}; }}
QToolButton:pressed {{ background: {t.boton_presionado}; }}
QToolButton:checked {{ background: {VERDE}; color: #000000; border-color: {VERDE_OSC}; font-weight: 600; }}
QToolBar#barra_dibujo QToolButton:checked:disabled {{ background: transparent; border-color: {t.borde}; }}
QToolButton#calcular {{ background: {VERDE}; color: #000000; border-color: {VERDE_OSC}; font-weight: 700;
                        padding: 0 10px; margin: 0 4px; }}
QToolButton#calcular:hover {{ background: #3DFF94; }}
QToolButton#calcular:disabled {{ background: {t.boton_presionado}; border-color: {t.boton_presionado};
                                 color: {t.texto_deshab}; }}
QToolButton[modo="true"] {{ border-color: {t.borde}; border-radius: 0px; padding: 0 12px; margin: 0px; }}
QToolButton[modo="true"]:disabled {{ color: {t.texto_deshab}; }}
QToolButton[modo="true"]:checked:disabled {{ background: {VERDE}; color: #000000; }}
QRadioButton::indicator {{ width: 13px; height: 13px; border-radius: 7px; border: 1px solid {t.check_borde};
                          background: {t.campo}; }}
QRadioButton::indicator:checked {{ border: 4px solid {VERDE_OSC}; background: {t.campo}; width: 7px; height: 7px; }}
QRadioButton::indicator:hover {{ border-color: {VERDE_OSC}; }}
QSplitter::handle {{ background: {t.divisor}; }}
QSplitter::handle:vertical {{ height: 5px; }}
QSplitter::handle:horizontal {{ width: 5px; }}
QScrollArea {{ border: none; background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {t.scroll}; border-radius: 4px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: {t.scroll_hover}; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: {t.scroll}; border-radius: 4px; min-width: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0px; height: 0px; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
QMenuBar {{ background: {t.tarjeta}; border-bottom: 1px solid {t.borde_suave}; }}
QMenuBar::item:selected {{ background: {t.menu_hover}; }}
QMenu {{ background: {t.tarjeta}; border: 1px solid {t.borde}; }}
QMenu::item:selected {{ background: {t.menu_hover}; color: {t.seleccion_texto if t.nombre == "oscuro" else t.texto}; }}
QMenu::item:disabled {{ color: {t.texto_deshab}; }}
QMenu::separator {{ height: 1px; background: {t.borde}; margin: 3px 6px; }}
QStatusBar {{ background: {t.tarjeta}; border-top: 1px solid {t.borde_suave}; color: {t.atenuado}; }}
QStatusBar QLabel {{ color: {t.atenuado}; }}
QMessageBox, QDialog, QFileDialog {{ background: {t.tarjeta}; }}
QMessageBox QLabel {{ color: {t.texto}; background: transparent; }}
QToolTip {{ background: {t.tarjeta}; color: {t.texto}; border: 1px solid {t.borde}; }}
QProgressBar {{ border: 1px solid {t.borde}; border-radius: 4px; background: {t.campo}; text-align: center; }}
QProgressBar::chunk {{ background: {VERDE}; border-radius: 3px; }}
QFrame#tarjeta {{ background: {t.tarjeta}; border: 1px solid {t.borde}; border-radius: 8px; }}
QLabel[nota="true"] {{ color: {t.atenuado}; font-weight: normal; }}
QLabel[caja] {{ border-radius: 6px; padding: 6px 8px; border: 1px solid {t.info[2]}; background: {t.info[1]};
                color: {t.info[0]}; }}
QLabel[caja="cumple"] {{ color: {t.cumple[0]}; background: {t.cumple[1]}; border-color: {t.cumple[2]}; }}
QLabel[caja="nocumple"] {{ color: {t.nocumple[0]}; background: {t.nocumple[1]}; border-color: {t.nocumple[2]}; }}
QLabel[caja="aviso"] {{ color: {t.aviso[0]}; background: {t.aviso[1]}; border-color: {t.aviso[2]}; }}
QLabel[caja="info"] {{ color: {t.info[0]}; background: {t.info[1]}; border-color: {t.info[2]}; }}
QLabel[insignia="true"] {{ background: {t.atenuado}; color: {t.tarjeta}; border-radius: 10px; font-weight: 700; }}
QLabel[titulo="true"] {{ font-weight: 600; font-size: 12pt; color: {t.texto}; }}
"""


def paleta(t: Tema) -> QPalette:
    """Paleta fija del tema: los diálogos del sistema (avisos, guardar, abrir) no toman el modo de Windows."""
    p = QPalette()
    R = QPalette.ColorRole
    for rol, color in ((R.Window, t.ventana), (R.WindowText, t.texto), (R.Base, t.campo),
                       (R.AlternateBase, t.alterna), (R.Text, t.texto), (R.Button, t.tarjeta),
                       (R.ButtonText, t.texto), (R.ToolTipBase, t.tarjeta), (R.ToolTipText, t.texto),
                       (R.PlaceholderText, t.texto_deshab), (R.Highlight, t.seleccion),
                       (R.HighlightedText, t.seleccion_texto), (R.Link, VERDE_OSC), (R.BrightText, "#ffffff")):
        p.setColor(rol, QColor(color))
    for rol in (R.WindowText, R.Text, R.ButtonText):
        p.setColor(QPalette.ColorGroup.Disabled, rol, QColor(t.texto_deshab))
    return p


def aplicar_tema(app, t: Tema) -> None:
    """Aplica el tema a toda la aplicación (paleta y hoja de estilo); las ventanas abiertas se repintan solas."""
    try:
        app.styleHints().setColorScheme(Qt.ColorScheme.Dark if t.nombre == "oscuro" else Qt.ColorScheme.Light)
    except AttributeError:
        pass
    app.setPalette(paleta(t))
    app.setStyleSheet(hoja_estilo(t))


def poner_caja(etiqueta: QLabel, tipo: str) -> None:
    """Da a una etiqueta el aspecto de recuadro de estado ("cumple", "nocumple", "aviso" o "info"); sigue al tema."""
    if etiqueta.property("caja") != tipo:
        etiqueta.setProperty("caja", tipo)
        etiqueta.style().unpolish(etiqueta)
        etiqueta.style().polish(etiqueta)


def grupo(titulo: str) -> tuple[QGroupBox, QGridLayout]:
    g = QGroupBox(titulo)
    lay = QGridLayout(g)
    lay.setContentsMargins(8, 10, 8, 8)
    lay.setHorizontalSpacing(6)
    lay.setVerticalSpacing(4)
    return g, lay


def columna_izquierda(ancho: int | None = 370) -> tuple[QScrollArea, QVBoxLayout]:
    """Columna de datos con desplazamiento vertical si no cabe; `ancho=None` la deja al ancho de su contenedor."""
    area = QScrollArea()
    area.setWidgetResizable(True)
    if ancho is not None:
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
    lbl.setProperty("nota", "true")
    return lbl
