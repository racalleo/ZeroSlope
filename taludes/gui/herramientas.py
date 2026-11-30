"""Lógica de selección y de dibujo del lienzo, sin Qt (se prueba con pytest puro).

Las referencias de línea son las de `Proyecto.linea`: ("superficie",), ("contacto", k) y ("freatico",).
Una carga se identifica con ("puntual", i) o ("distribuida", i).
"""

from __future__ import annotations

import math

from ..motor.geometria import Polilinea, cruces
from .vista import Vista

ALTO_FLECHA = 48.0       # altura en pantalla de la flecha de una carga puntual (px)
ALTO_BLOQUE = 30.0       # altura en pantalla del bloque de una carga distribuida (px)


def lineas(proyecto):
    """(ref, puntos) de la superficie, los contactos y el nivel freático, en ese orden."""
    yield ("superficie",), proyecto.superficie
    for k, c in enumerate(proyecto.contactos):
        yield ("contacto", k), c
    if proyecto.nivel_freatico is not None:
        yield ("freatico",), proyecto.nivel_freatico


# ------------------------------------------------------------------ selección
def punto_mas_cercano(proyecto, vista: Vista, px: float, py: float, tol: float = 8.0):
    """(ref, i) del vértice a menos de `tol` px de (px, py), o None. Gana el más cercano (ante empate, la superficie)."""
    mejor, mejor_d = None, tol
    for ref, pts in lineas(proyecto):
        for i, (x, y) in enumerate(pts):
            qx, qy = vista.a_pantalla(x, y)
            d = math.hypot(qx - px, qy - py)
            if d < mejor_d or (d <= mejor_d and mejor is None):
                mejor, mejor_d = (ref, i), d
    return mejor


def segmento_mas_cercano(proyecto, vista: Vista, px: float, py: float, tol: float = 6.0, solo_ref=None):
    """(ref, i, (x, y)) del segmento i (entre los vértices i e i+1) a menos de `tol` px, con la proyección del punto
    sobre él en coordenadas del mundo; o None. `solo_ref` limita la búsqueda a una línea."""
    mejor, mejor_d = None, tol
    for ref, pts in lineas(proyecto):
        if solo_ref is not None and ref != solo_ref:
            continue
        for i in range(len(pts) - 1):
            ax, ay = vista.a_pantalla(*pts[i])
            bx, by = vista.a_pantalla(*pts[i + 1])
            dx, dy = bx - ax, by - ay
            L2 = dx * dx + dy * dy
            t = 0.0 if L2 == 0 else min(max(((px - ax) * dx + (py - ay) * dy) / L2, 0.0), 1.0)
            d = math.hypot(ax + t * dx - px, ay + t * dy - py)
            if d < mejor_d:
                (x0, y0), (x1, y1) = pts[i], pts[i + 1]
                mejor, mejor_d = (ref, i, (x0 + t * (x1 - x0), y0 + t * (y1 - y0))), d
    return mejor


def _y_superficie(proyecto, x: float):
    try:
        return Polilinea(tuple(map(tuple, proyecto.superficie))).y_en(x)
    except ValueError:
        return None


def carga_mas_cercana(proyecto, vista: Vista, px: float, py: float, tol: float = 6.0):
    """("puntual"|"distribuida", i) de la carga bajo el cursor, o None."""
    for i, c in enumerate(proyecto.cargas_puntuales):
        y = _y_superficie(proyecto, c["x"])
        if y is None:
            continue
        cx, cy = vista.a_pantalla(c["x"], y)
        if abs(px - cx) <= tol and cy - ALTO_FLECHA - tol <= py <= cy + tol:
            return "puntual", i
    for i, c in enumerate(proyecto.cargas_distribuidas):
        x0, _ = vista.a_pantalla(c["x_ini"], 0.0)
        x1, _ = vista.a_pantalla(c["x_fin"], 0.0)
        if not x0 - tol <= px <= x1 + tol:
            continue
        mx, _ = vista.a_mundo(min(max(px, x0), x1), 0.0)
        y = _y_superficie(proyecto, mx)
        if y is None:
            continue
        _, cy = vista.a_pantalla(mx, y)
        if cy - ALTO_BLOQUE - tol <= py <= cy + tol:
            return "distribuida", i
    return None


# ------------------------------------------------------------------ dibujo de estratos
def franjas(proyecto) -> list[tuple[int, list[tuple[float, float]]]]:
    """Polígonos (en el mundo) de cada estrato, de arriba hacia abajo, hasta y_fondo. Lo que no se pueda construir
    (modelo inválido) se omite."""
    try:
        sup = Polilinea(tuple(map(tuple, proyecto.superficie)))
    except ValueError:
        return []
    cont = []
    for c in proyecto.contactos:
        try:
            cont.append(Polilinea(tuple(map(tuple, c))))
        except ValueError:
            cont.append(None)
    xs = set(sup.vertices_x())
    for c in cont:
        if c is not None:
            xs.update(x for x in c.vertices_x() if sup.x_min <= x <= sup.x_max)
            xs.update(cruces(c, sup, sup.x_min, sup.x_max))
    xs = sorted(xs)

    def borde(k: int | None):
        """Función y(x) de la frontera superior del estrato k (k = -1 es la superficie)."""
        if k is None or k < 0:
            return sup.y_en
        c = cont[k]
        if c is None:
            raise ValueError
        return lambda x: min(c.y_en(x), sup.y_en(x))

    res = []
    for e in range(len(cont) + 1):
        try:
            arriba = borde(e - 1)
            techo = [(x, arriba(x)) for x in xs]
            if e < len(cont):
                abajo = borde(e)
                base = [(x, abajo(x)) for x in reversed(xs)]
            else:
                base = [(x, proyecto.y_fondo) for x in reversed(xs)]
            res.append((e, techo + base))
        except ValueError:
            continue
    return res


def contacto_recortado(proyecto, k: int) -> list[tuple[float, float]]:
    """Puntos (en el mundo) del contacto k recortado a la superficie, ĉ(x) = min(c(x), g(x)); [] si no se puede."""
    try:
        sup = Polilinea(tuple(map(tuple, proyecto.superficie)))
        c = Polilinea(tuple(map(tuple, proyecto.contactos[k])))
        xs = {x for x in sup.vertices_x() + c.vertices_x() if sup.x_min <= x <= sup.x_max}
        xs.update(cruces(c, sup, sup.x_min, sup.x_max))
        return [(x, min(c.y_en(x), sup.y_en(x))) for x in sorted(xs)]
    except (ValueError, IndexError):
        return []


def estrato_en_punto(proyecto, vista: Vista, px: float, py: float) -> int | None:
    x, y = vista.a_mundo(px, py)
    return proyecto.estrato_en(x, y)


# ------------------------------------------------------------------ trazado de una línea nueva
class Trazado:
    """Puntos que el usuario va dando con la herramienta Superficie, Contacto o Nivel freático."""

    def __init__(self):
        self.puntos: list[tuple[float, float]] = []

    def agregar(self, x: float, y: float) -> None:
        if self.puntos and not x > self.puntos[-1][0]:
            raise ValueError(f"el punto debe quedar a la derecha del anterior (x > {self.puntos[-1][0]:.2f} m)")
        self.puntos.append((x, y))

    def quitar_ultimo(self) -> None:
        if self.puntos:
            self.puntos.pop()

    def listo(self) -> bool:
        return len(self.puntos) >= 2

    def limpiar(self) -> None:
        self.puntos.clear()
