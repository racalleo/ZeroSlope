"""Lienzo de la pestaña Análisis: el talud con la grilla de centros, las tangencias y el círculo definido, editables."""

from __future__ import annotations

import math
from dataclasses import asdict

from .. import calculo
from . import estilo
from .lienzo_talud import LienzoModelo
from .vista import ajustar_a_grilla

TOL_ASA = 9.0


class LienzoPerezoso(LienzoModelo):
    """Lienzo del modelo que no se dibuja mientras su pestaña está oculta: se dibuja al mostrarla (las ediciones de
    otras pestañas son muchas y estos dibujos son los más costosos)."""

    reservar_leyenda = False         # True en las figuras de la memoria: el encuadre deja sitio a la leyenda (arriba)

    def _texto_leyenda(self) -> str:
        return ""

    def ajustar_vista(self, redibujar: bool = True):
        texto = self._texto_leyenda()
        if not (self.reservar_leyenda and texto):
            return super().ajustar_vista(redibujar)
        x_min, y_min, x_max, y_max = self._caja_vista()
        if self.width() > 0:
            self.vista.redimensionar(self.width(), self.height())
        margen = 46 + 20 * (self.escala_texto - 1.0)
        self.vista.ajustar(x_min, y_min, x_max, y_max, margen=margen)
        alto_leyenda = self.rect_leyenda(texto)[3] + 8
        extra = max(alto_leyenda - margen, 0.0) / self.vista.escala
        self.vista.ajustar(x_min, y_min, x_max, y_max + extra, margen=margen)
        self._ajustado = True
        self._manual = False
        if redibujar:
            self.redibujar()

    def redibujar(self, forzar: bool = False):
        if not forzar and not self.isVisibleTo(self.window()):
            self._sucio = True
            return
        self._sucio = False
        super().redibujar()

    def showEvent(self, e):  # noqa: N802
        super().showEvent(e)
        if getattr(self, "_sucio", False):
            self.redibujar()

    def rect_leyenda(self, texto: str, x: float = 10.0, y: float = 10.0):
        """Rectángulo (x0, y0, x1, y1) que ocupa `leyenda(texto)`."""
        item = {"c": [x + 7, y + 4], "text": texto, "font": ("Segoe UI", 9, "bold"), "anchor": "nw"}
        caja = self._caja_texto(item)
        return x, y, x + caja.width() + 14, y + caja.height() + 8

    def leyenda(self, texto: str, color: str, fondo: str, x: float = 10.0, y: float = 10.0):
        """Recuadro de texto en la esquina superior izquierda del lienzo."""
        x0, y0, x1, y1 = self.rect_leyenda(texto, x, y)
        self.create_rectangle(x0, y0, x1, y1, fill=fondo, outline=color)
        self.create_text(x + 7, y + 4, text=texto, anchor="nw", fill=color, font=("Segoe UI", 9, "bold"))


class LienzoAnalisis(LienzoPerezoso):
    """Edita `analisis` del proyecto con el mouse. Esquinas: cambian el tamaño de la grilla; dentro: la mueven.
    En modo círculo: el centro se arrastra y el asa de la derecha cambia el radio."""

    def __init__(self, documento, mensaje=None):
        super().__init__(documento, mensaje)
        self.ajuste = True
        self.bloqueado = False                 # True mientras corre el cálculo
        self._arrastre = None
        self.al_coordenadas = None
        self.bind("<Button-1>", self._presionar)
        self.bind("<B1-Motion>", self._arrastrar)
        self.bind("<ButtonRelease-1>", self._soltar)
        self.bind("<Motion>", self._mover_cursor)
        self.bind("<Leave>", lambda _e: self.al_coordenadas and self.al_coordenadas(None, None))

    @property
    def paso(self) -> float:
        return self.paso_grilla

    @paso.setter
    def paso(self, v: float):
        self.paso_grilla = v

    # ------------------------------------------------------------------ valores efectivos
    def _efectivos(self):
        """(grilla, tangencias) que se usan o None si el modelo no es válido."""
        try:
            return calculo.grilla_efectiva(self.documento.proyecto)
        except (ValueError, TypeError, KeyError):
            return None

    def _caja_vista(self):
        x0, y0, x1, y1 = super()._caja_vista()
        p = self.documento.proyecto
        if p.analisis["modo"] == "circulo" and p.analisis["circulo"] is not None:
            c = p.analisis["circulo"]
            x0, x1 = min(x0, c["xc"]), max(x1, c["xc"])
            y1 = max(y1, c["yc"] + 0.05 * abs(c["yc"] - y0))
        else:
            ef = self._efectivos()
            if ef is not None:
                g, _t = ef
                x0, x1 = min(x0, g.x_min), max(x1, g.x_max)
                y1 = max(y1, g.y_max + 0.04 * (g.y_max - y0))
        return x0, y0, x1, y1

    # ------------------------------------------------------------------ dibujo
    def _dibujar_extra(self, p):
        if p.analisis["modo"] == "circulo":
            self._dibujar_circulo(p)
        else:
            self._dibujar_grilla_centros()

    def _dibujar_grilla_centros(self):
        ef = self._efectivos()
        if ef is None:
            return
        g, t = ef
        ancho = self.vista.ancho
        for y, texto in ((t.y_min, "tangencia más profunda"), (t.y_max, "tangencia más alta")):
            _, py = self._a_px(0, y)
            self.create_line(0, py, ancho, py, fill=self.tema.tangencia, width=1, dash=(6, 4))
            self.create_text(ancho - 4, py - 2, text=f"{texto}: y = {_n(y)}", anchor="se", fill=self.tema.tangencia,
                             font=("Segoe UI", 8))
        x0, y0 = self._a_px(g.x_min, g.y_min)
        x1, y1 = self._a_px(g.x_max, g.y_max)
        self.create_rectangle(x0, y0, x1, y1, outline=estilo.VERDE_OSC, width=1.6)
        if g.nx * g.ny <= 2500:
            for xc, yc in g.centros():
                px, py = self._a_px(xc, yc)
                self.create_oval(px - 2, py - 2, px + 2, py + 2, fill=self.tema.texto_dibujo, outline="")
        for x, y in ((g.x_min, g.y_min), (g.x_min, g.y_max), (g.x_max, g.y_min), (g.x_max, g.y_max)):
            px, py = self._a_px(x, y)
            self.create_rectangle(px - 5, py - 5, px + 5, py + 5, fill=estilo.VERDE, outline=estilo.VERDE_OSC,
                                  width=1.4)
        self.create_text((x0 + x1) / 2, min(y0, y1) - 6, text=f"Grilla de centros {g.nx} x {g.ny}", anchor="s",
                         fill=self.tema.texto_dibujo, font=("Segoe UI", 8, "bold"))

    def _dibujar_circulo(self, p):
        c = p.analisis["circulo"]
        if c is None:
            return
        cx, cy = self._a_px(c["xc"], c["yc"])
        r = c["R"] * self.vista.escala
        self.create_oval(cx - r, cy - r, cx + r, cy + r, outline=self.tema.arco, width=1.8)
        self.create_line(cx, cy, cx + r, cy, fill=self.tema.arco, width=1, dash=(4, 3))
        self.create_oval(cx - 6, cy - 6, cx + 6, cy + 6, fill=estilo.VERDE, outline=estilo.VERDE_OSC, width=1.6)
        self.create_rectangle(cx + r - 5, cy - 5, cx + r + 5, cy + 5, fill=estilo.VERDE, outline=estilo.VERDE_OSC,
                              width=1.4)
        self.create_text(cx + r / 2, cy - 4, text=f"R = {_n(c['R'])} m", anchor="s", fill=self.tema.arco,
                         font=("Segoe UI", 8, "bold"))
        self.create_text(cx + 9, cy + 9, text=f"({_n(c['xc'])}; {_n(c['yc'])})", anchor="nw", fill=self.tema.arco,
                         font=("Segoe UI", 8))

    # ------------------------------------------------------------------ mouse
    def _punto_mundo(self, ev) -> tuple[float, float]:
        x, y = self.vista.a_mundo(ev.x, ev.y)
        if self.ajuste:
            x, y = ajustar_a_grilla(x, self.paso), ajustar_a_grilla(y, self.paso)
        return round(x, 6), round(y, 6)

    def _cerca(self, ev, x: float, y: float, tol: float = TOL_ASA) -> bool:
        px, py = self._a_px(x, y)
        return math.hypot(px - ev.x, py - ev.y) <= tol

    def _presionar(self, ev):
        self.documento.cortar_fusion()
        self._arrastre = None
        if self.bloqueado:
            return
        p = self.documento.proyecto
        if p.analisis["modo"] == "circulo":
            c = p.analisis["circulo"]
            if c is None:
                return
            if self._cerca(ev, c["xc"] + c["R"], c["yc"]):
                self._arrastre = ("radio", dict(c))
            elif self._cerca(ev, c["xc"], c["yc"]):
                self._arrastre = ("centro", dict(c))
            return
        ef = self._efectivos()
        if ef is None:
            return
        g = asdict(ef[0])
        for x, y, fijo in ((g["x_min"], g["y_min"], (g["x_max"], g["y_max"])),
                           (g["x_min"], g["y_max"], (g["x_max"], g["y_min"])),
                           (g["x_max"], g["y_min"], (g["x_min"], g["y_max"])),
                           (g["x_max"], g["y_max"], (g["x_min"], g["y_min"]))):
            if self._cerca(ev, x, y):
                self._arrastre = ("esquina", g, fijo)
                return
        mx, my = self.vista.a_mundo(ev.x, ev.y)
        if g["x_min"] <= mx <= g["x_max"] and g["y_min"] <= my <= g["y_max"]:
            self._arrastre = ("mover", g, self._punto_mundo(ev))

    def _arrastrar(self, ev):
        if self._arrastre is None or self.bloqueado:
            return
        x, y = self._punto_mundo(ev)
        tipo = self._arrastre[0]
        if tipo == "esquina":
            _, g, (fx, fy) = self._arrastre
            nuevo = {**g, "x_min": min(fx, x), "x_max": max(fx, x), "y_min": min(fy, y), "y_max": max(fy, y)}
            self._poner("Mover grilla", grilla=nuevo)
        elif tipo == "mover":
            _, g, (x0, y0) = self._arrastre
            dx, dy = x - x0, y - y0
            nuevo = {**g, "x_min": g["x_min"] + dx, "x_max": g["x_max"] + dx,
                     "y_min": g["y_min"] + dy, "y_max": g["y_max"] + dy}
            self._poner("Mover grilla", grilla=nuevo)
        elif tipo == "centro":
            _, c = self._arrastre
            self._poner("Mover círculo", circulo={**c, "xc": x, "yc": y})
        else:
            _, c = self._arrastre
            r = math.hypot(x - c["xc"], y - c["yc"])
            if r > 0:
                self._poner("Cambiar radio", circulo={**c, "R": r})

    def _poner(self, descripcion: str, **campos):
        try:
            self.documento.editar(descripcion, lambda q: q.poner_analisis(**campos), fusionar=True)
        except ValueError as e:
            self.mensaje(str(e))

    def _soltar(self, _ev):
        self._arrastre = None
        self.documento.cortar_fusion()

    def _mover_cursor(self, ev):
        if self.al_coordenadas:
            x, y = self.vista.a_mundo(ev.x, ev.y)
            self.al_coordenadas(x, y)


def _n(v: float) -> str:
    t = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if t in ("-0", "") else t
