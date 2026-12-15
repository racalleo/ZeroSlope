"""Iconos propios de línea (SVG de `recursos/iconos/`, 24 x 24, trazo 1.6), pintados con el color del tema.

El directorio `gui/iconos/` (flechas y marca de las casillas de la hoja de estilo) es otra cosa: aquí solo están los
iconos de menús y barras. Al cambiar de tema hay que volver a pedirlos (`icono(nombre, tema)`).
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

from .tema import Tema

CARPETA = Path(__file__).parent / "recursos" / "iconos"
NEGRO = "#000000"               # sobre el verde de marca (herramienta activa y Calcular)
LADOS = (16, 20, 24, 32, 48)    # tamaños que se rasterizan (pantallas con escala)


def nombres() -> tuple[str, ...]:
    return tuple(sorted(f.stem for f in CARPETA.glob("*.svg")))


@lru_cache(maxsize=None)
def _fuente(nombre: str) -> str:
    ruta = CARPETA / f"{nombre}.svg"
    if not ruta.is_file():
        raise ValueError(f"no existe el icono {nombre!r}")
    return ruta.read_text(encoding="utf-8")


def pixmap(nombre: str, color: str, lado: int = 24) -> QPixmap:
    """Icono rasterizado en un solo color, con fondo transparente."""
    datos = QByteArray(_fuente(nombre).replace("currentColor", color).encode("utf-8"))
    pm = QPixmap(lado, lado)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    QSvgRenderer(datos).render(p, QRectF(0, 0, lado, lado))
    p.end()
    return pm


def icono(nombre: str, tema: Tema, activo_negro: bool = True, color: str | None = None) -> QIcon:
    """QIcon del tema: color del texto, gris deshabilitado y, si la acción está marcada, negro (fondo verde).

    `color` fuerza un color (el botón Calcular, con fondo verde, lleva el icono negro)."""
    ic = QIcon()
    normal = color or tema.texto
    for lado in LADOS:
        ic.addPixmap(pixmap(nombre, normal, lado), QIcon.Mode.Normal, QIcon.State.Off)
        ic.addPixmap(pixmap(nombre, NEGRO if activo_negro else normal, lado), QIcon.Mode.Normal, QIcon.State.On)
        ic.addPixmap(pixmap(nombre, tema.texto_deshab, lado), QIcon.Mode.Disabled, QIcon.State.Off)
        ic.addPixmap(pixmap(nombre, tema.texto_deshab, lado), QIcon.Mode.Disabled, QIcon.State.On)
    return ic
