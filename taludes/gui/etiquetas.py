"""Colocación de etiquetas sin superponerse. Lógica pura (sin Qt): recibe rectángulos y devuelve posiciones.

Un rectángulo es la tupla (x0, y0, x1, y1) en píxeles de pantalla, con y creciendo hacia abajo.
"""

from __future__ import annotations

Rect = tuple[float, float, float, float]


def choca(a: Rect, b: Rect, holgura: float = 0.0) -> bool:
    """True si los rectángulos se solapan (o quedan a menos de `holgura` píxeles)."""
    return not (a[2] + holgura <= b[0] or b[2] + holgura <= a[0] or a[3] + holgura <= b[1] or b[3] + holgura <= a[1])


def dentro(r: Rect, limites: Rect) -> bool:
    return r[0] >= limites[0] and r[1] >= limites[1] and r[2] <= limites[2] and r[3] <= limites[3]


def rect_centrado(cx: float, cy: float, ancho: float, alto: float) -> Rect:
    return cx - ancho / 2, cy - alto / 2, cx + ancho / 2, cy + alto / 2


def desplazamientos(ancho: float, alto: float) -> list[tuple[float, float]]:
    """Desplazamientos (dx, dy) a probar, del más cercano al más lejano, alrededor de la posición ideal."""
    h, w = alto + 2.0, ancho * 0.6 + 4.0
    base = [(0.0, 0.0), (0.0, -h), (0.0, h), (-w, 0.0), (w, 0.0), (-w, -h), (w, -h), (-w, h), (w, h),
            (0.0, -2 * h), (0.0, 2 * h), (-2 * w, 0.0), (2 * w, 0.0)]
    return base


def candidatos(cx: float, cy: float, ancho: float, alto: float, extra: list[tuple[float, float]] | None = None
               ) -> list[Rect]:
    """Rectángulos candidatos: el ideal centrado en (cx, cy), los desplazados y, al final, `extra` (centros)."""
    out = [rect_centrado(cx + dx, cy + dy, ancho, alto) for dx, dy in desplazamientos(ancho, alto)]
    out += [rect_centrado(x, y, ancho, alto) for x, y in (extra or [])]
    return out


class Colocador:
    """Reparte etiquetas en una vista: cada una toma el primer candidato que no choca con lo ya ocupado."""

    def __init__(self, limites: Rect | None = None, holgura: float = 2.0):
        self.limites = limites
        self.holgura = holgura
        self.ocupados: list[Rect] = []

    def ocupar(self, r: Rect) -> None:
        """Reserva una zona (leyenda, recuadro de información) que ninguna etiqueta debe tapar."""
        self.ocupados.append(r)

    def libre(self, r: Rect) -> bool:
        if self.limites is not None and not dentro(r, self.limites):
            return False
        return not any(choca(r, o, self.holgura) for o in self.ocupados)

    def colocar(self, lista: list[Rect]) -> Rect | None:
        """Primer candidato libre (queda ocupado) o None si ninguno cabe: la etiqueta se omite."""
        for r in lista:
            if self.libre(r):
                self.ocupados.append(r)
                return r
        return None
