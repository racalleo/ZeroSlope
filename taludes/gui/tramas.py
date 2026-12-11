"""Tramas de los materiales: motivos geométricos dibujados con QPainter sobre el polígono de un estrato.

Sin imágenes: cada trama es un patrón de puntos, líneas y trazos pintado en tinta oscura sutil (negra en el tema
claro, blanca en el oscuro) con el polígono como recorte. El tamaño del motivo es constante en pantalla: el polígono
llega en píxeles y el motivo no escala con el zoom.
"""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap, QPolygonF

from ..proyecto import TRAMAS
NOMBRES = {"ninguna": "Ninguna", "arena": "Arena", "arcilla": "Arcilla", "limo": "Limo", "grava": "Grava",
           "relleno": "Relleno", "roca": "Roca", "turba": "Turba"}


def _tinta(tinta: str, alfa: float, ancho: float = 1.0) -> QPen:
    c = QColor(tinta)
    c.setAlphaF(alfa)
    p = QPen(c, ancho)
    p.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    return p


def _rejilla(caja: QRectF, paso_x: float, paso_y: float):
    """(fila, columna, x, y) de los nodos de una cuadrícula anclada al origen de la pantalla que cubre `caja`."""
    f0, f1 = math.floor(caja.top() / paso_y) - 1, math.ceil(caja.bottom() / paso_y) + 1
    c0, c1 = math.floor(caja.left() / paso_x) - 1, math.ceil(caja.right() / paso_x) + 1
    for f in range(f0, f1 + 1):
        for c in range(c0, c1 + 1):
            yield f, c, c * paso_x, f * paso_y


def _azar(f: int, c: int, k: int = 0) -> float:
    """Número determinista en [0, 1) por celda: los motivos irregulares no cambian entre repintados."""
    n = (f * 73856093) ^ (c * 19349663) ^ (k * 83492791)
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return (n ^ (n >> 16)) % 10000 / 10000.0


def _arena(p: QPainter, caja: QRectF):
    paso = 9.0
    p.setBrush(p.pen().color())
    for f, c, x, y in _rejilla(caja, paso, paso):
        dx = paso / 2 if f % 2 else 0.0
        p.drawEllipse(QPointF(x + dx, y), 0.9, 0.9)


def _arcilla(p: QPainter, caja: QRectF):
    paso_y, largo, hueco = 10.0, 12.0, 9.0
    ciclo = largo + hueco
    for f, c, _x, y in _rejilla(caja, ciclo, paso_y):
        x = c * ciclo + (ciclo / 2 if f % 2 else 0.0)
        p.drawLine(QPointF(x, y), QPointF(x + largo, y))


def _limo(p: QPainter, caja: QRectF):
    paso_y, ciclo = 10.0, 22.0
    p.setBrush(p.pen().color())
    for f, c, _x, y in _rejilla(caja, ciclo, paso_y):
        x = c * ciclo + (ciclo / 2 if f % 2 else 0.0)
        p.drawEllipse(QPointF(x + 1.5, y), 0.9, 0.9)
        p.drawLine(QPointF(x + 7.0, y), QPointF(x + 15.0, y))


def _grava(p: QPainter, caja: QRectF):
    paso = 15.0
    p.setBrush(Qt.BrushStyle.NoBrush)
    for f, c, x, y in _rejilla(caja, paso, paso):
        if _azar(f, c, 1) < 0.25:
            continue
        cx = x + _azar(f, c, 2) * 6.0
        cy = y + _azar(f, c, 3) * 6.0
        forma = _azar(f, c, 4)
        if forma < 0.5:
            r = 2.0 + _azar(f, c, 5) * 1.5
            p.drawEllipse(QPointF(cx, cy), r, r)
        else:
            p.save()
            p.translate(cx, cy)
            p.rotate(_azar(f, c, 6) * 180.0)
            p.drawEllipse(QPointF(0, 0), 4.2, 2.4)
            p.restore()


def _relleno(p: QPainter, caja: QRectF):
    paso = 10.0
    # diagonales a 45 grados (x + y = const), de abajo a la izquierda hacia arriba a la derecha
    k0 = math.floor((caja.left() + caja.top()) / paso) - 1
    k1 = math.ceil((caja.right() + caja.bottom()) / paso) + 1
    for k in range(k0, k1 + 1):
        s = k * paso
        p.drawLine(QPointF(s - caja.top(), caja.top()), QPointF(s - caja.bottom(), caja.bottom()))


def _roca(p: QPainter, caja: QRectF):
    alto, ancho = 14.0, 28.0
    p.setBrush(Qt.BrushStyle.NoBrush)
    for f, c, _x, y in _rejilla(caja, ancho, alto):
        x = c * ancho + (ancho / 2 if f % 2 else 0.0)
        if (f + 2 * c) % 3 == 0:                    # bloque en "L": solo el lado superior e izquierdo
            p.drawPolyline(QPolygonF([QPointF(x + ancho, y), QPointF(x, y), QPointF(x, y + alto)]))
            p.drawLine(QPointF(x + 4, y + alto - 4), QPointF(x + ancho - 8, y + alto - 4))
        else:
            p.drawRect(QRectF(x, y, ancho, alto))


def _turba(p: QPainter, caja: QRectF):
    paso_x, paso_y = 15.0, 11.0
    p.setBrush(Qt.BrushStyle.NoBrush)
    for f, c, x, y in _rejilla(caja, paso_x, paso_y):
        x += paso_x / 2 if f % 2 else 0.0
        ruta = QPainterPath(QPointF(x, y))
        ruta.quadTo(QPointF(x + 3.5, y - 5.0), QPointF(x + 7.0, y))
        ruta.quadTo(QPointF(x + 10.5, y + 5.0), QPointF(x + 14.0, y))
        p.drawPath(ruta)


_MOTIVOS = {"arena": _arena, "arcilla": _arcilla, "limo": _limo, "grava": _grava, "relleno": _relleno,
            "roca": _roca, "turba": _turba}


def dibujar(p: QPainter, trama: str, poligono: QPolygonF, tinta: str, alfa: float,
            visible: QRectF | None = None) -> None:
    """Pinta la trama dentro de `poligono` (en píxeles). "ninguna" y las tramas desconocidas no pintan nada.
    `visible` (opcional) limita el motivo a la parte de la pantalla que se ve (con zoom, el polígono puede ser enorme)."""
    motivo = _MOTIVOS.get(trama)
    if motivo is None or poligono.size() < 3:
        return
    p.save()
    try:
        recorte = QPainterPath()
        recorte.addPolygon(poligono)
        recorte.closeSubpath()
        p.setClipPath(recorte, Qt.ClipOperation.IntersectClip)
        p.setPen(_tinta(tinta, alfa))
        p.setBrush(Qt.BrushStyle.NoBrush)
        caja = poligono.boundingRect()
        if visible is not None:
            caja = caja.intersected(visible)
        if caja.width() > 0 and caja.height() > 0:
            motivo(p, caja)
    finally:
        p.restore()


def muestra(color: str, trama: str, tema, ancho: int = 28, alto: int = 18) -> QPixmap:
    """Cuadrito con el color del material y su trama (para la tabla de materiales y la leyenda)."""
    pm = QPixmap(ancho, alto)
    pm.fill(QColor(color))
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    dibujar(p, trama, QPolygonF(QRectF(0, 0, ancho, alto)), tema.tinta_trama, tema.alfa_trama)
    p.setPen(QPen(QColor(tema.linea_contacto), 1))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawRect(QRectF(0.5, 0.5, ancho - 1, alto - 1))
    p.end()
    return pm
