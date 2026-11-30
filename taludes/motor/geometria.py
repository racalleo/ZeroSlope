"""Geometría plana del modelo: polilíneas y sus intersecciones. Unidades: m."""

from __future__ import annotations

import bisect
import math
from dataclasses import dataclass

TOL = 1e-9


@dataclass(frozen=True)
class Polilinea:
    """Línea quebrada con x estrictamente creciente (una función y(x))."""

    puntos: tuple[tuple[float, float], ...]

    def __post_init__(self) -> None:
        pts = tuple((float(x), float(y)) for x, y in self.puntos)
        object.__setattr__(self, "puntos", pts)
        object.__setattr__(self, "_xs", tuple(x for x, _ in pts))   # caché: se calcula una sola vez
        if len(pts) < 2:
            raise ValueError("una polilínea necesita al menos 2 puntos")
        for x, y in pts:
            if not (math.isfinite(x) and math.isfinite(y)):
                raise ValueError(f"las coordenadas deben ser números finitos (se recibió ({x}, {y}))")
        for (xa, _), (xb, _) in zip(pts, pts[1:]):
            if not xb > xa:
                raise ValueError(f"la coordenada x debe ser estrictamente creciente (se recibió {xa} y luego {xb})")

    @property
    def x_min(self) -> float:
        return self.puntos[0][0]

    @property
    def x_max(self) -> float:
        return self.puntos[-1][0]

    def vertices_x(self) -> tuple[float, ...]:
        return self._xs

    def y_en(self, x: float) -> float:
        """Altura y en x, por interpolación lineal. ValueError fuera de [x_min, x_max]."""
        if not (self.x_min - TOL <= x <= self.x_max + TOL):
            raise ValueError(f"x = {x} está fuera de la polilínea [{self.x_min}, {self.x_max}]")
        x = min(max(x, self.x_min), self.x_max)
        xs = self._xs
        i = min(max(bisect.bisect_right(xs, x) - 1, 0), len(xs) - 2)
        (xa, ya), (xb, yb) = self.puntos[i], self.puntos[i + 1]
        return ya + (yb - ya) * (x - xa) / (xb - xa)


def cruces(p: Polilinea, q: Polilinea, x0: float, x1: float) -> list[float]:
    """x donde p − q cambia de signo dentro de (x0, x1), de menor a mayor."""
    cortes = {x0, x1}
    for x in p.vertices_x() + q.vertices_x():
        if x0 < x < x1:
            cortes.add(x)
    cortes = sorted(cortes)
    dif = [p.y_en(x) - q.y_en(x) for x in cortes]
    res = []
    for (xa, da), (xb, db) in zip(zip(cortes, dif), zip(cortes[1:], dif[1:])):
        if (da < 0 < db) or (da > 0 > db):
            res.append(xa + (xb - xa) * da / (da - db))
    return res


def cortes_circulo(p: Polilinea, xc: float, yc: float, R: float) -> list[tuple[float, float]]:
    """Puntos (x, y) donde el círculo completo corta la polilínea, ordenados por x, sin repetir vértices."""
    pts: list[tuple[float, float]] = []
    for (xa, ya), (xb, yb) in zip(p.puntos, p.puntos[1:]):
        dx, dy = xb - xa, yb - ya
        fx, fy = xa - xc, ya - yc
        a = dx * dx + dy * dy
        b = 2 * (fx * dx + fy * dy)
        c = fx * fx + fy * fy - R * R
        disc = b * b - 4 * a * c
        if disc < 0:
            continue
        raiz = math.sqrt(disc)
        for t in sorted({(-b - raiz) / (2 * a), (-b + raiz) / (2 * a)}):
            if -1e-12 <= t <= 1 + 1e-12:
                t = min(max(t, 0.0), 1.0)
                pts.append((xa + t * dx, ya + t * dy))
    pts.sort()
    unicos: list[tuple[float, float]] = []
    for x, y in pts:
        if unicos and abs(x - unicos[-1][0]) <= TOL and abs(y - unicos[-1][1]) <= TOL:
            continue
        unicos.append((x, y))
    return unicos
