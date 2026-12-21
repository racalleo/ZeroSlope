"""Lienzos del modo Resultados: círculo crítico con la masa deslizante y las dovelas, y mapa de FS por centro."""

from __future__ import annotations

import math

from ..formato import estado_color, fs_texto, num
from . import estilo
from .lienzo_analisis import LienzoPerezoso
from .lienzo_talud import FUENTE

# Escala del mapa: del FS más bajo (rojo) al más alto del rango (verde); más oscura que el verde de marca para que
# se vea sobre fondo blanco
ESCALA = ((0.0, (192, 57, 43)), (0.5, (230, 176, 0)), (1.0, (39, 150, 80)))


def color_escala(t: float) -> str:
    """Color hexadecimal de la escala de rojo (t = 0) a verde (t = 1)."""
    t = min(max(t, 0.0), 1.0)
    for (t0, c0), (t1, c1) in zip(ESCALA, ESCALA[1:]):
        if t <= t1:
            u = (t - t0) / (t1 - t0)
            return "#{:02x}{:02x}{:02x}".format(*(round(a + (b - a) * u) for a, b in zip(c0, c1)))
    return "#{:02x}{:02x}{:02x}".format(*ESCALA[-1][1])


def _y_arco(c, x: float) -> float:
    return c.yc - math.sqrt(max(c.R * c.R - (x - c.xc) ** 2, 0.0))


class LienzoCirculoCritico(LienzoPerezoso):
    """El talud con el arco de falla del círculo crítico, la masa deslizante sombreada, las dovelas y el recuadro del
    FS. Solo se dibuja el arco (de entrada a salida), no el círculo completo; el centro se marca únicamente si cabe
    en la vista, que se encuadra a talud + arco."""

    def __init__(self, documento, mensaje=None):
        super().__init__(documento, mensaje)
        self.analisis = None             # AnalisisCirculo
        self.leyenda_texto = ""
        self.estado = "sin resultado"

    def mostrar(self, analisis, leyenda_texto: str, estado: str):
        self.analisis, self.leyenda_texto, self.estado = analisis, leyenda_texto, estado
        if not self._manual:
            self.ajustar_vista(redibujar=False)
        self.redibujar()

    def _arco(self):
        """(x_entrada, x_salida) del arco de falla o None si no hay un círculo válido."""
        a = self.analisis
        if a is None or not a.discretizacion.valida:
            return None
        return a.discretizacion.x_entrada, a.discretizacion.x_salida

    def _caja_vista(self):
        """Talud + arco de falla; el centro del círculo nunca se incluye (suele quedar lejos y achica el dibujo)."""
        x0, y0, x1, y1 = super()._caja_vista()
        arco = self._arco()
        if arco is not None:
            c = self.analisis.circulo
            xe, xs = arco
            ys = [_y_arco(c, xe), _y_arco(c, xs)]
            if xe < c.xc < xs:
                ys.append(c.yc - c.R)                   # punto más bajo del arco
            x0, x1 = min(x0, xe), max(x1, xs)
            y0, y1 = min(y0, *ys), max(y1, *ys)
        return x0, y0, x1, y1

    def _texto_leyenda(self) -> str:
        return self.leyenda_texto

    def _reservar(self, p):
        super()._reservar(p)
        if self.leyenda_texto:
            self._colocador.ocupar(self.rect_leyenda(self.leyenda_texto))

    def centro_a_la_vista(self) -> bool:
        """True si el centro del círculo cae dentro de la vista (con un margen de 12 px)."""
        a = self.analisis
        if a is None:
            return False
        cx, cy = self._a_px(a.circulo.xc, a.circulo.yc)
        return 12 <= cx <= self.vista.ancho - 12 and 12 <= cy <= self.vista.alto - 12

    def _dibujar_extra(self, p):
        a = self.analisis
        t = self.tema
        fg, bg = estado_color(self.estado, t)
        if self.leyenda_texto:
            self.leyenda(self.leyenda_texto, fg, bg)
        arco = self._arco()
        if a is None or arco is None:
            return
        c, d = a.circulo, a.discretizacion
        sup = self.documento.proyecto
        from ..motor.geometria import Polilinea
        s = Polilinea(tuple(map(tuple, sup.superficie)))
        xe, xs = arco
        arriba = [xe] + [x for x in s.vertices_x() if xe < x < xs] + [xs]
        n = 80
        arco_x = [xe + (xs - xe) * i / n for i in range(n + 1)]
        masa = [self._a_px(x, s.y_en(x)) for x in arriba] + [self._a_px(x, _y_arco(c, x)) for x in reversed(arco_x)]
        self.create_polygon(*[v for q in masa for v in q], fill=t.masa, stipple="gray50", outline="")
        for xb in d.bordes:
            x_a, y_a = self._a_px(xb, s.y_en(xb))
            x_b, y_b = self._a_px(xb, _y_arco(c, xb))
            self.create_line(x_a, y_a, x_b, y_b, fill=t.trazo, width=0.9, dash=(4, 3))
        self.create_line(*[v for x in arco_x for v in self._a_px(x, _y_arco(c, x))], fill=t.arco, width=2.6,
                         tags="arco")
        if self.centro_a_la_vista():
            cx, cy = self._a_px(c.xc, c.yc)
            self.create_line(cx, cy, *self._a_px(xs, _y_arco(c, xs)), fill=t.arco, width=1, dash=(5, 4))
            self.create_oval(cx - 4, cy - 4, cx + 4, cy + 4, fill=estilo.VERDE, outline=estilo.VERDE_OSC, width=1.4,
                             tags="centro")
            self.create_text(cx + 8, cy - 4, text=f"({num(c.xc, 2)}; {num(c.yc, 2)})", anchor="sw", fill=t.arco,
                             font=("Segoe UI", 8), tags="centro")


class LienzoMapaFS(LienzoPerezoso):
    """Los centros de la grilla coloreados por FS (rojo = menor, verde = mayor), con el mínimo marcado."""

    def __init__(self, documento, mensaje=None):
        super().__init__(documento, mensaje)
        self.mapa: tuple = ()
        self.metodo = "bishop"
        self.titulo = ""

    def mostrar(self, mapa, metodo: str, titulo: str):
        self.mapa, self.metodo, self.titulo = tuple(mapa), metodo, titulo
        if not self._manual:
            self.ajustar_vista(redibujar=False)
        self.redibujar()

    def _texto_leyenda(self) -> str:
        return self.titulo

    def _reservar(self, p):
        super()._reservar(p)
        if self.titulo:
            self._colocador.ocupar(self.rect_leyenda(self.titulo))
        for m in self.mapa:                                     # los puntos de la grilla: ningún rótulo los tapa
            px, py = self._a_px(m.xc, m.yc)
            self._colocador.ocupar((px - 7.0, py - 7.0, px + 7.0, py + 7.0))
        if self.mapa:                                           # la escala de colores, arriba a la derecha
            e = self.escala_texto
            self._colocador.ocupar((self.vista.ancho - 106.0 * e, 26.0, self.vista.ancho - 4.0, 40.0 + 162.0 * e))

    def _fs(self, m):
        return m.valor(self.metodo)

    def _caja_vista(self):
        x0, y0, x1, y1 = super()._caja_vista()
        if self.mapa:
            xs = [m.xc for m in self.mapa]
            ys = [m.yc for m in self.mapa]
            x0, x1 = min(x0, min(xs)), max(x1, max(xs))
            y1 = max(y1, max(ys) + 0.04 * (max(ys) - y0))
        return x0, y0, x1, y1

    def rango(self):
        """(fs mínimo, fs máximo de la escala) de los centros con solución; None si no hay."""
        vals = [self._fs(m) for m in self.mapa if self._fs(m) is not None]
        if not vals:
            return None
        lo = min(vals)
        hi = min(max(vals), max(lo * 1.8, lo + 0.5))
        return lo, max(hi, lo + 1e-9)

    def _dibujar_extra(self, _p):
        rango = self.rango()
        if self.titulo:
            self.leyenda(self.titulo, self.tema.info[0], self.tema.info[1])
        if rango is None:
            return
        lo, hi = rango
        xs = sorted({m.xc for m in self.mapa})
        ys = sorted({m.yc for m in self.mapa})
        paso_px = min([(b - a) * self.vista.escala for a, b in zip(xs, xs[1:])]
                      + [(b - a) * self.vista.escala for a, b in zip(ys, ys[1:])] + [18.0])
        radio = min(max(paso_px * 0.38, 2.5), 9.0)
        minimo = None
        for m in self.mapa:
            fs = self._fs(m)
            px, py = self._a_px(m.xc, m.yc)
            if fs is None:
                self.create_line(px - radio, py - radio, px + radio, py + radio, fill=self.tema.mapa_nulo, width=1)
                self.create_line(px - radio, py + radio, px + radio, py - radio, fill=self.tema.mapa_nulo, width=1)
                continue
            self.create_oval(px - radio, py - radio, px + radio, py + radio, fill=color_escala((fs - lo) / (hi - lo)),
                             outline=self.tema.tarjeta, width=0.8)
            if minimo is None or fs < minimo[0]:
                minimo = (fs, px, py)
        if minimo is not None:
            fs, px, py = minimo
            self.create_oval(px - radio - 4, py - radio - 4, px + radio + 4, py + radio + 4, outline=self.tema.trazo, width=2)
            self.leyenda(f"FS mínimo = {fs_texto(fs)}", self.tema.texto, self.tema.tarjeta_dibujo, px + radio + 9, py - 13)
        self._leyenda_escala(lo, hi)

    def _leyenda_escala(self, lo: float, hi: float):
        e = self.escala_texto
        ancho, alto = 18, 150
        x = self.vista.ancho - 100 * e
        y0 = 40
        n = 30
        for i in range(n):
            t = 1 - (i + 0.5) / n
            self.create_rectangle(x, y0 + alto * i / n, x + ancho, y0 + alto * (i + 1) / n + 1, fill=color_escala(t),
                                  outline="")
        self.create_rectangle(x, y0, x + ancho, y0 + alto, outline=self.tema.rotulo_eje, width=1)
        self.create_text(x + ancho + 5, y0, text=(f"{num(hi, 2)} o más" if self._hay_mas(hi) else num(hi, 2)),
                         anchor="w", fill=self.tema.texto_dibujo, font=FUENTE)
        self.create_text(x + ancho + 5, y0 + alto, text=num(lo, 2), anchor="w", fill=self.tema.texto_dibujo, font=FUENTE)
        self.create_text(x + ancho / 2, y0 - 6, text="FS", anchor="s", fill=self.tema.texto_dibujo, font=("Segoe UI", 8, "bold"))

    def _hay_mas(self, hi: float) -> bool:
        return any(self._fs(m) is not None and self._fs(m) > hi + 1e-9 for m in self.mapa)

