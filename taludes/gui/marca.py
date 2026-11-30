"""Identidad del producto ZeroSlope y de su desarrolladora COTA CERO INGENIERÍA: ícono, logos, derechos reservados,
ventana «Acerca de» y pantalla de inicio."""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QSplashScreen, QVBoxLayout

from .. import version

RECURSOS = Path(__file__).parent / "recursos"
EMPRESA = version.EMPRESA
LEMA = "Ingeniería al siguiente nivel"
PRODUCTO = version.PRODUCTO
DESCRIPCION = version.DESCRIPCION
PROGRAMA = version.PROGRAMA
VERSION = version.VERSION
VERDE = "#08FE75"
TITULO = PROGRAMA


def derechos() -> str:
    return f"© {date.today().year} {EMPRESA}. Todos los derechos reservados."


def ruta(nombre: str) -> str:
    return str(RECURSOS / nombre)


def icono() -> QIcon:
    """Ícono del programa."""
    return QIcon(ruta("zeroslope.ico"))


def icono_producto(alto: int) -> QPixmap:
    return QPixmap(ruta("zeroslope.png")).scaledToHeight(alto, Qt.TransformationMode.SmoothTransformation)


def registrar_en_windows():
    """Hace que la barra de tareas de Windows muestre el ícono del programa y no el de Python."""
    if sys.platform.startswith("win"):
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("CotaCero.ZeroSlope.1")
        except (OSError, AttributeError):
            pass


def logo(alto: int) -> QPixmap:
    """Logo horizontal (isotipo + COTA CERO + lema) escalado a la altura indicada."""
    return QPixmap(ruta("logo_cota_cero.png")).scaledToHeight(alto, Qt.TransformationMode.SmoothTransformation)


def isotipo(alto: int) -> QPixmap:
    return QPixmap(ruta("isotipo.png")).scaledToHeight(alto, Qt.TransformationMode.SmoothTransformation)


def pantalla_inicio() -> QSplashScreen:
    """Pantalla de inicio: ícono y nombre de ZeroSlope, y abajo «Desarrollado por» con el logo de COTA CERO."""
    W, H = 640, 330
    lienzo = QPixmap(W, H)
    lienzo.fill(QColor("white"))
    p = QPainter(lienzo)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    ic = icono_producto(96)
    f = QFont("Segoe UI", 34)
    f.setBold(True)
    p.setFont(f)
    ancho_txt = p.fontMetrics().horizontalAdvance(PRODUCTO)
    x0 = (W - (ic.width() + 22 + ancho_txt)) // 2
    p.drawPixmap(x0, 40, ic)
    p.setPen(QColor("#111111"))
    p.drawText(x0 + ic.width() + 22, 40, ancho_txt + 4, 96, Qt.AlignmentFlag.AlignVCenter, PRODUCTO)
    f = QFont("Segoe UI", 12)
    f.setBold(True)
    p.setFont(f)
    p.setPen(QColor("#222222"))
    p.drawText(0, 150, W, 26, Qt.AlignmentFlag.AlignHCenter, f"{DESCRIPCION} - versión {VERSION}")
    p.setFont(QFont("Segoe UI", 8))
    p.setPen(QColor("#666666"))
    p.drawText(0, 200, W, 18, Qt.AlignmentFlag.AlignHCenter, "Desarrollado por")
    lg = logo(46)
    p.drawPixmap((W - lg.width()) // 2, 220, lg)
    p.drawText(0, 282, W, 18, Qt.AlignmentFlag.AlignHCenter, derechos())
    p.fillRect(0, H - 14, W, 14, QColor(VERDE))
    p.end()
    s = QSplashScreen(lienzo)
    s.setWindowIcon(icono())
    return s


def _enlaces() -> str:
    """Enlaces de la ventana Acerca de: Instagram de la empresa."""
    enlaces = [("Instagram", version.URL_INSTAGRAM)]
    estilo_enlace = "color:#111111; text-decoration:underline;"
    return " - ".join(f"<a href='{url}' style='{estilo_enlace}'>{titulo}</a>" for titulo, url in enlaces)


class AcercaDe(QDialog):
    def __init__(self, padre=None):
        super().__init__(padre)
        self.setWindowTitle(f"Acerca de {PRODUCTO}")
        self.setWindowIcon(icono())
        self.setStyleSheet("QDialog { background: #ffffff; }")
        vl = QVBoxLayout(self)
        vl.setContentsMargins(28, 24, 28, 18)
        vl.setSpacing(10)
        cab = QHBoxLayout()
        cab.addStretch(1)
        ic = QLabel()
        ic.setPixmap(icono_producto(72))
        cab.addWidget(ic)
        nombre = QLabel(PRODUCTO)
        nombre.setStyleSheet("font-size:26pt; font-weight:700; color:#111111; padding-left:10px;")
        cab.addWidget(nombre)
        cab.addStretch(1)
        vl.addLayout(cab)
        franja = QLabel()
        franja.setFixedHeight(5)
        franja.setStyleSheet(f"background:{VERDE}; border-radius:2px;")
        vl.addWidget(franja)
        texto = QLabel(
            f"<p style='font-size:12pt; font-weight:600; margin:4px 0;'>{DESCRIPCION}</p>"
            f"<p style='margin:2px 0;'>Versión {VERSION}</p>"
            "<p style='margin:8px 0 2px 0;'>Análisis de estabilidad de taludes por equilibrio límite: Fellenius y "
            "Bishop simplificado, búsqueda del círculo crítico, nivel freático, cargas y sismo pseudo-estático, con "
            "verificación según NEC, NSR-10 y CE.020.</p>"
            "<p style='margin:2px 0;'>Unidades MKS (m, tonf, tonf/m³, tonf/m², grados).</p>"
            f"<p style='margin:12px 0 0 0; color:#555;'>{derechos()}</p>"
            "<p style='margin:2px 0; color:#777; font-size:8pt;'>Los resultados deben ser revisados por un "
            "ingeniero responsable.</p>"
            f"<p style='margin:10px 0 0 0;'>{_enlaces()}</p>")
        texto.setWordWrap(True)
        texto.setTextFormat(Qt.TextFormat.RichText)
        texto.setOpenExternalLinks(True)
        texto.setFixedWidth(470)
        vl.addWidget(texto)
        por = QLabel("Desarrollado por")
        por.setStyleSheet("color:#777; font-size:8pt;")
        por.setAlignment(Qt.AlignmentFlag.AlignCenter)
        vl.addWidget(por)
        lg = QLabel()
        lg.setPixmap(logo(54))
        lg.setAlignment(Qt.AlignmentFlag.AlignCenter)
        vl.addWidget(lg)
        fila = QHBoxLayout()
        fila.addStretch(1)
        b = QPushButton("Cerrar")
        b.setProperty("primario", True)
        b.clicked.connect(self.accept)
        fila.addWidget(b)
        vl.addLayout(fila)


class PieDerechos(QLabel):
    """Etiqueta de la barra de estado: ícono pequeño + derechos reservados."""

    def __init__(self):
        super().__init__()
        self.setTextFormat(Qt.TextFormat.RichText)
        self.setText(f"<img src='{ruta('zeroslope.png')}' height='14' style='vertical-align:middle'> "
                     f"&nbsp;{derechos()}")
        self.setStyleSheet("color:#555; padding-right:8px;")
