"""Transformación entre el mundo (m, eje y hacia arriba) y la pantalla (px, eje y hacia abajo). Sin Qt."""

from __future__ import annotations

ESCALA_MIN = 0.5      # px/m
ESCALA_MAX = 2000.0


class Vista:
    """`escala` px/m; (x0, y0) es el punto del mundo en la esquina inferior izquierda del lienzo."""

    def __init__(self, ancho: float, alto: float):
        self.ancho = float(ancho)
        self.alto = float(alto)
        self.escala = 10.0
        self.x0 = 0.0
        self.y0 = 0.0

    def a_pantalla(self, x: float, y: float) -> tuple[float, float]:
        return (x - self.x0) * self.escala, self.alto - (y - self.y0) * self.escala

    def a_mundo(self, px: float, py: float) -> tuple[float, float]:
        return self.x0 + px / self.escala, self.y0 + (self.alto - py) / self.escala

    def zoom(self, px: float, py: float, factor: float) -> None:
        """Cambia la escala dejando fijo el punto del mundo que está bajo (px, py)."""
        x, y = self.a_mundo(px, py)
        self.escala = min(max(self.escala * factor, ESCALA_MIN), ESCALA_MAX)
        self.x0 = x - px / self.escala
        self.y0 = y - (self.alto - py) / self.escala

    def desplazar(self, dpx: float, dpy: float) -> None:
        """Arrastra el dibujo dpx, dpy píxeles (el contenido sigue al mouse)."""
        self.x0 -= dpx / self.escala
        self.y0 += dpy / self.escala

    def ajustar(self, x_min: float, y_min: float, x_max: float, y_max: float, margen: float = 40.0) -> None:
        """Encuadra el recuadro del mundo, centrado y con el margen indicado (px)."""
        ancho = max(x_max - x_min, 1e-9)
        alto = max(y_max - y_min, 1e-9)
        util_x = max(self.ancho - 2 * margen, 1.0)
        util_y = max(self.alto - 2 * margen, 1.0)
        self.escala = min(max(min(util_x / ancho, util_y / alto), ESCALA_MIN), ESCALA_MAX)
        cx, cy = (x_min + x_max) / 2, (y_min + y_max) / 2
        self.x0 = cx - self.ancho / 2 / self.escala
        self.y0 = cy - self.alto / 2 / self.escala

    def redimensionar(self, ancho: float, alto: float) -> None:
        """Cambia el tamaño del lienzo conservando la escala y el punto de la esquina inferior izquierda."""
        y_sup = self.y0 + self.alto / self.escala
        self.ancho, self.alto = float(ancho), float(alto)
        self.y0 = y_sup - self.alto / self.escala     # la esquina superior izquierda queda fija en pantalla


def ajustar_a_grilla(v: float, paso: float) -> float:
    """Redondea v al múltiplo más cercano de paso (sin paso, no cambia)."""
    if not paso or paso <= 0:
        return v
    return round(v / paso) * paso
