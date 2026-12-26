"""Imágenes del asistente de instalación con la marca (BMP de 24 bits para Inno Setup).

- asistente.bmp (164×314 y 2x 328×628): franja lateral negra con el ícono, "ZeroSlope" y "COTA CERO INGENIERÍA".
- asistente_chico.bmp (55×55 y 2x 110×110): ícono de ZeroSlope.
Uso: python instalador/imagenes.py
"""
import sys
from pathlib import Path

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

AQUI = Path(__file__).resolve().parent
SVG = AQUI.parent / "taludes" / "gui" / "recursos" / "zeroslope.svg"
NEGRO, VERDE = QColor("#0B0B0B"), QColor("#08FE75")


def _lienzo(w, h, fondo):
    img = QImage(w, h, QImage.Format.Format_RGB32)
    img.fill(fondo)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    return img, p


def grande(k: int) -> QImage:
    w, h = 164 * k, 314 * k
    img, p = _lienzo(w, h, NEGRO)
    QSvgRenderer(str(SVG)).render(p, QRectF(w * 0.2, 46 * k, w * 0.6, w * 0.6))
    p.setPen(QColor("white"))
    f = QFont("Segoe UI", 15 * k)
    f.setBold(True)
    p.setFont(f)
    p.drawText(QRectF(0, 160 * k, w, 30 * k), Qt.AlignmentFlag.AlignHCenter, "ZeroSlope")
    p.setFont(QFont("Segoe UI", 7 * k))
    p.setPen(QColor("#BBBBBB"))
    p.drawText(QRectF(0, 190 * k, w, 18 * k), Qt.AlignmentFlag.AlignHCenter, "Estabilidad de taludes")
    p.fillRect(QRectF(0, 262 * k, w, 3 * k), VERDE)
    p.setFont(QFont("Segoe UI", 6 * k))
    p.drawText(QRectF(0, 272 * k, w, 16 * k), Qt.AlignmentFlag.AlignHCenter, "COTA CERO INGENIERÍA")
    p.end()
    return img


def chico(k: int) -> QImage:
    img, p = _lienzo(55 * k, 55 * k, QColor("white"))
    QSvgRenderer(str(SVG)).render(p, QRectF(0, 0, 55 * k, 55 * k))
    p.end()
    return img


def generar() -> None:
    app = QGuiApplication.instance() or QGuiApplication(sys.argv)  # noqa: F841
    destino = AQUI / "imagenes"
    destino.mkdir(exist_ok=True)
    for k, sufijo in ((1, ""), (2, "_2x")):
        grande(k).save(str(destino / f"asistente{sufijo}.bmp"))
        chico(k).save(str(destino / f"asistente_chico{sufijo}.bmp"))


if __name__ == "__main__":
    generar()
    print("imágenes en", AQUI / "imagenes")
