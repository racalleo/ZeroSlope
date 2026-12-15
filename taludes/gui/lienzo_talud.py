"""Lienzos del talud: dibujo del modelo (base compartida) y edición con el mouse."""

from __future__ import annotations

import math
import textwrap

from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QMenu

from .. import unidades
from . import estilo, herramientas as h, tema as _tema
from .etiquetas import Colocador, candidatos, rect_centrado
from .qtk import Evento, Lienzo, mensajes
from .vista import Vista, ajustar_a_grilla

TOL_VERTICE = 8.0
TOL_LINEA = 6.0
PASOS_BONITOS = (0.05, 0.1, 0.2, 0.25, 0.5, 1, 2, 2.5, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000, 5000)
FUENTE = ("Segoe UI", 8)
FUENTE_NEGRITA = ("Segoe UI", 8, "bold")


def _num_u(v: float, sistema: str) -> str:
    """Valor ya convertido, con los decimales del sistema y sin ceros sobrantes."""
    d = unidades.decimales("fuerza", sistema)
    t = f"{v:.{min(d, 2)}f}".rstrip("0").rstrip(".") if d else f"{v:.0f}"
    return "0" if t in ("-0", "") else t


def _num(v: float) -> str:
    t = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if t in ("-0", "") else t


class LienzoModelo(Lienzo):
    """Dibuja el modelo (estratos, líneas, agua, cargas, cuadrícula). Zoom con la rueda (hacia el cursor),
    desplazamiento con el botón central, doble clic central para ajustar la vista y menú con el clic derecho.
    No edita nada: lo hereda `LienzoTalud`."""

    def __init__(self, documento, mensaje=None):
        super().__init__()
        self.documento = documento
        self.mensaje = mensaje or (lambda texto: None)
        self.vista = Vista(600, 400)
        self.paso_grilla = 0.5
        self.vertices_visibles = False
        self.estrato_sel: int | None = None
        self.sel_ref = None                    # línea seleccionada
        self.sel_punto: int | None = None      # vértice seleccionado de esa línea
        self.sel_carga = None                  # ("puntual" | "distribuida", i)
        self._proyecto_id = None
        self._ajustado = False
        self._manual = False                   # el usuario hizo zoom o desplazó: ya no se reencuadra solo
        self._pan = None
        self.al_coordenadas = None             # (x, y) al mover el cursor; (None, None) al salir
        self.acciones_extra: list = []         # [(texto, fn)] que se añaden al menú del clic derecho
        self.bind("<Motion>", self._coordenadas)
        self.bind("<Leave>", self._sin_coordenadas)
        self.bind("<Double-Button-2>", lambda _e: self.ajustar_vista())
        self.bind("<Button-3>", self._clic_derecho)
        self.bind("<Configure>", self._al_redimensionar)
        self.bind("<MouseWheel>", self._rueda)
        self.bind("<ButtonPress-2>", self._pan_inicio)
        self.bind("<B2-Motion>", self._pan_mover)
        self.bind("<ButtonRelease-2>", self._pan_fin)
        documento.suscribir(self._al_cambiar)
        _tema.suscribir(self._al_tema)

    def _al_tema(self):
        if self.tema_fijo is None:
            self.redibujar()

    # ------------------------------------------------------------------ vista
    def _al_redimensionar(self, _ev=None):
        self.vista.redimensionar(max(self.width(), 1), max(self.height(), 1))
        if not self._manual and self.width() > 80 and self.height() > 80:
            self.ajustar_vista(redibujar=False)
        self.redibujar()

    def _caja_vista(self) -> tuple[float, float, float, float]:
        """(x_min, y_min, x_max, y_max) del mundo que debe quedar a la vista; las subclases la amplían."""
        p = self.documento.proyecto
        try:
            xs = [x for x, _ in p.superficie]
            ys = [y for _, y in p.superficie]
            x_min, x_max = min(xs), max(xs)
            y_min = min(p.y_fondo, *ys)
            y_max = max(ys)
            alto = max(y_max - y_min, 1.0)
            y_max += 0.18 * alto               # lugar para cargas y rótulos
        except (ValueError, TypeError):
            x_min, y_min, x_max, y_max = 0.0, 0.0, 30.0, 10.0
        return x_min, y_min, x_max, y_max

    def ajustar_vista(self, redibujar: bool = True):
        x_min, y_min, x_max, y_max = self._caja_vista()
        if self.width() > 0:
            self.vista.redimensionar(self.width(), self.height())
        self.vista.ajustar(x_min, y_min, x_max, y_max, margen=46)
        self._ajustado = True
        self._manual = False
        if redibujar:
            self.redibujar()

    def _coordenadas(self, ev):
        if self.al_coordenadas:
            self.al_coordenadas(*self.vista.a_mundo(ev.x, ev.y))

    def _sin_coordenadas(self, _ev):
        if self.al_coordenadas:
            self.al_coordenadas(None, None)

    def acercar(self, factor: float):
        """Acerca (factor > 1) o aleja manteniendo fijo el centro del lienzo."""
        self._manual = True
        self.vista.zoom(self.vista.ancho / 2, self.vista.alto / 2, factor)
        self.redibujar()

    # ------------------------------------------------------------------ menú del clic derecho
    def menu_contextual(self, ev) -> list:
        """Entradas del clic derecho: (texto, fn), (texto, [entradas]) para un submenú o None para un separador."""
        return [("Ajustar vista", self.ajustar_vista), *self.acciones_extra]

    def _clic_derecho(self, ev):
        entradas = self.menu_contextual(ev)
        if entradas:
            self._mostrar_menu(entradas, ev)

    def _mostrar_menu(self, entradas: list, ev):
        def llenar(menu, lista):
            for entrada in lista:
                if entrada is None:
                    menu.addSeparator()
                elif isinstance(entrada[1], list):
                    llenar(menu.addMenu(entrada[0]), entrada[1])
                else:
                    menu.addAction(entrada[0]).triggered.connect(lambda _c=False, f=entrada[1]: f())

        menu = QMenu(self)
        llenar(menu, entradas)
        menu.exec(self.mapToGlobal(QPoint(int(ev.x), int(ev.y))))
        menu.deleteLater()

    def _rueda(self, ev):
        self._manual = True
        self.vista.zoom(ev.x, ev.y, 1.15 if ev.delta > 0 else 1 / 1.15)
        self.redibujar()

    def _pan_inicio(self, ev):
        self._pan = (ev.x, ev.y)

    def _pan_mover(self, ev):
        if self._pan is None:
            return
        self._manual = True
        self.vista.desplazar(ev.x - self._pan[0], ev.y - self._pan[1])
        self._pan = (ev.x, ev.y)
        self.redibujar()

    def _pan_fin(self, _ev):
        self._pan = None

    # ------------------------------------------------------------------ selección
    def _validar_seleccion(self):
        p = self.documento.proyecto
        if self.sel_ref is not None:
            try:
                n = len(p.linea(self.sel_ref))
            except ValueError:
                self.sel_ref = self.sel_punto = None
            else:
                if self.sel_punto is not None and self.sel_punto >= n:
                    self.sel_punto = None
        if self.sel_carga is not None:
            tipo, i = self.sel_carga
            lista = p.cargas_puntuales if tipo == "puntual" else p.cargas_distribuidas
            if i >= len(lista):
                self.sel_carga = None
        if self.estrato_sel is not None and self.estrato_sel >= len(p.asignacion):
            self.estrato_sel = None

    def _al_cambiar(self):
        if id(self.documento.proyecto) != self._proyecto_id:
            self._proyecto_id = id(self.documento.proyecto)
            self.sel_ref = self.sel_punto = self.sel_carga = self.estrato_sel = None
            self.ajustar_vista(redibujar=False)
        self._validar_seleccion()
        self.redibujar()

    # ------------------------------------------------------------------ dibujo
    def _a_px(self, x: float, y: float) -> tuple[float, float]:
        return self.vista.a_pantalla(x, y)

    def exportar_png(self, ruta: str, escala: float = 2.5) -> str:
        """PNG del dibujo siempre con el tema claro (papel), sea cual sea el de la pantalla."""
        previo = self.tema_fijo
        self.tema_fijo = _tema.CLARO
        try:
            self.redibujar(forzar=True)
            return super().exportar_png(ruta, escala)
        finally:
            self.tema_fijo = previo
            self.redibujar(forzar=True)

    def redibujar(self, forzar: bool = False):
        self.delete("all")
        p = self.documento.proyecto
        self._colocador = Colocador((2.0, 2.0, self.vista.ancho - 2.0, self.vista.alto - 2.0))
        self._rotulos_carga: dict = {}
        for previo in (self._reservar, self._planear_cargas):
            try:
                previo(p)
            except (ValueError, KeyError, TypeError, IndexError, ZeroDivisionError, OverflowError):
                continue
        for parte in (self._dibujar_grilla, self._dibujar_estratos, self._dibujar_lineas, self._dibujar_agua,
                      self._dibujar_cargas, self._dibujar_vertices, self._dibujar_extra, self._dibujar_problemas,
                      self._dibujar_leyenda):
            try:
                parte(p)
            except (ValueError, KeyError, TypeError, IndexError, ZeroDivisionError, OverflowError):
                continue        # el dibujo omite lo que no pueda pintar
        self.update()

    def _paso_visible(self) -> float:
        for s in PASOS_BONITOS:
            if s >= self.paso_grilla and s * self.vista.escala >= 22:
                return s
        return PASOS_BONITOS[-1]

    def _dibujar_grilla(self, _p):
        v = self.vista
        t = self.tema
        paso = self._paso_visible()
        x_a, y_b = v.a_mundo(0, v.alto)
        x_b, y_a = v.a_mundo(v.ancho, 0)
        cada = max(1, math.ceil(64 / (paso * v.escala)))
        n0, n1 = math.ceil(x_a / paso), math.floor(x_b / paso)
        for n in range(n0, n1 + 1):
            px, _ = self._a_px(n * paso, 0)
            eje = n == 0
            self.create_line(px, 0, px, v.alto, fill=t.cuadricula_eje if eje else t.cuadricula, width=1)
            if n % cada == 0:
                self._rotulo_eje(px, v.alto - 3, _num(n * paso), "s")
        n0, n1 = math.ceil(y_b / paso), math.floor(y_a / paso)
        cada_y = max(1, math.ceil(40 / (paso * v.escala)))
        for n in range(n0, n1 + 1):
            _, py = self._a_px(0, n * paso)
            eje = n == 0
            self.create_line(0, py, v.ancho, py, fill=t.cuadricula_eje if eje else t.cuadricula, width=1)
            if n % cada_y == 0:
                self._rotulo_eje(4, py - 2, _num(n * paso), "sw")

    def _rotulo_eje(self, x: float, y: float, texto: str, ancla: str) -> None:
        """Número de un eje, solo si cabe entero en el lienzo (no se dibujan números cortados en los bordes)."""
        item = {"c": [x, y], "text": texto, "anchor": ancla, "font": FUENTE}
        caja = self._caja_texto(item)
        if caja.left() >= 0 and caja.right() <= self.vista.ancho and caja.top() >= 0 and caja.bottom() <= self.vista.alto:
            self.create_text(x, y, text=texto, anchor=ancla, fill=self.tema.rotulo_eje, font=FUENTE)

    def _color_estrato(self, p, e: int) -> str:
        try:
            return p.materiales[p.asignacion[e]].color
        except (IndexError, TypeError):
            return "#dddddd"

    def _trama_estrato(self, p, e: int, pts: list[float]):
        try:
            trama = p.materiales[p.asignacion[e]].trama
        except (IndexError, TypeError):
            return
        if trama != "ninguna" and len(pts) >= 6:
            self.create_trama(*pts, trama=trama, tinta=self.tema.tinta_trama, alfa=self.tema.alfa_trama)

    def _rotulo_estrato(self, p, e: int, poly):
        """Etiqueta "Estrato n - Material" en el lugar más ancho del estrato que esté libre; si no cabe, se omite
        (la leyenda ya identifica el material)."""
        m = len(poly) // 2
        techo, base = poly[:m], list(reversed(poly[m:]))
        nombre = p.materiales[p.asignacion[e]].nombre
        texto = f"Estrato {e + 1} - {nombre}"
        w, h = self._medida_texto(texto, FUENTE_NEGRITA)
        # centros posibles: en cada vértice y a media distancia entre vértices, con el espesor en píxeles
        centros = []
        for k in range(m):
            centros.append((techo[k][0], (techo[k][1] + base[k][1]) / 2, techo[k][1] - base[k][1]))
            if k + 1 < m:
                centros.append(((techo[k][0] + techo[k + 1][0]) / 2,
                                (techo[k][1] + base[k][1] + techo[k + 1][1] + base[k + 1][1]) / 4,
                                (techo[k][1] - base[k][1] + techo[k + 1][1] - base[k + 1][1]) / 2))
        centros = [c for c in centros if c[2] * self.vista.escala >= h + 8]
        centros.sort(key=lambda c: -c[2])
        lista = []
        for x, y, _esp in centros:
            px, py = self._a_px(x, y)
            px = min(max(px, w / 2 + 6), self.vista.ancho - w / 2 - 6)
            lista.append(rect_centrado(px, py, w, h))
        r = self._colocador.colocar(lista)
        if r is not None:
            self._etiqueta(r, texto, self.tema.texto_dibujo, FUENTE_NEGRITA)

    def _dibujar_estratos(self, p):
        for e, poly in h.franjas(p):
            pts = [c for x, y in poly for c in self._a_px(x, y)]
            self.create_polygon(*pts, fill=self._color_estrato(p, e), outline="")
            self._trama_estrato(p, e, pts)
            self._rotulo_estrato(p, e, poly)
        if self.estrato_sel is not None:
            for e, poly in h.franjas(p):
                if e == self.estrato_sel:
                    pts = [c for x, y in poly for c in self._a_px(x, y)]
                    pts += pts[:2]
                    self.create_line(*pts, fill=estilo.VERDE_OSC, width=3)

    def _pts(self, puntos) -> list[float]:
        return [c for x, y in puntos for c in self._a_px(x, y)]

    def _dibujar_lineas(self, p):
        # los contactos se dibujan recortados a la superficie (como los usa el motor)
        recortes = [h.contacto_recortado(p, k) for k in range(len(p.contactos))]
        if self.sel_ref is not None and self.sel_ref[0] == "contacto" and self.sel_ref[1] < len(recortes):
            if len(recortes[self.sel_ref[1]]) >= 2:
                self.create_line(*self._pts(recortes[self.sel_ref[1]]), fill=self.tema.halo, width=9)
        if self.sel_ref == ("superficie",):
            self.create_line(*self._pts(p.superficie), fill=self.tema.halo, width=9)
        for pts in recortes:
            if len(pts) >= 2:
                self.create_line(*self._pts(pts), fill=self.tema.linea_contacto, width=1.6)
        self.create_line(*self._pts(p.superficie), fill=self.tema.trazo, width=3)

    def _dibujar_agua(self, p):
        if p.nivel_freatico is None:
            return
        if self.sel_ref == ("freatico",):
            self.create_line(*self._pts(p.nivel_freatico), fill=self.tema.halo, width=9)
        self.create_line(*self._pts(p.nivel_freatico), fill=self.tema.agua, width=2, dash=(7, 4))
        from ..motor.geometria import Polilinea
        lin = Polilinea(tuple(map(tuple, p.nivel_freatico)))
        x = lin.x_min + 0.08 * (lin.x_max - lin.x_min)
        px, py = self._a_px(x, lin.y_en(x))
        self.create_polygon(px - 7, py - 17, px + 7, py - 17, px, py - 5, fill=self.tema.agua, outline="")
        for dy, ancho in ((-2, 12), (2, 7)):
            self.create_line(px - ancho / 2, py + dy, px + ancho / 2, py + dy, fill=self.tema.agua, width=1.6)

    # ------------------------------------------------------------------ etiquetas sin superponer
    def _medida_texto(self, texto: str, fuente) -> tuple[float, float]:
        caja = self._caja_texto({"c": [0, 0], "text": texto, "font": fuente, "anchor": "nw"})
        return caja.width(), caja.height()

    def _rect_ideal(self, texto: str, cx: float, y_base: float):
        """Rectángulo del rótulo centrado en cx con su borde inferior en y_base (la posición sin colisiones)."""
        w, h = self._medida_texto(texto, FUENTE_NEGRITA)
        return rect_centrado(cx, y_base - h / 2, w, h)

    def _etiqueta(self, rect, texto: str, color: str, fuente):
        """Texto sobre un fondo semitransparente del color de la tarjeta (se lee sobre cualquier estrato)."""
        x0, y0, x1, y1 = rect
        self.create_rectangle(x0 - 2, y0 - 1, x1 + 3, y1 + 1, fill=self.tema.tarjeta_dibujo, outline="",
                              stipple="gray75")
        self.create_text(x0, y0, text=texto, anchor="nw", fill=color, font=fuente)

    def _texto_carga(self, tipo: str, c: dict) -> str:
        """Rótulo de una carga con su valor en el sistema de unidades del proyecto."""
        sis = self.documento.proyecto.unidades
        extra = f" x {_num(c.get('factor', 1.0))}" if c.get("factor", 1.0) != 1.0 else ""
        if tipo == "puntual":
            v = unidades.convertir(c["P"], "fuerza", sis)
            return f"P = {_num_u(v, sis)} {unidades.etiqueta('fuerza', sis)}{extra}"
        v = unidades.convertir(c["q"], "presion", sis)
        return f"q = {_num_u(v, sis)} {unidades.etiqueta('presion', sis)}{extra}"

    def _reservar(self, p):
        """Zonas que ninguna etiqueta debe tapar: la leyenda de materiales (las subclases añaden las suyas)."""
        g = self._geometria_leyenda(p)
        if g is not None:
            self._colocador.ocupar(g[0])

    def _planear_cargas(self, p):
        """Coloca primero los rótulos de las cargas (más importantes que los de los estratos)."""
        from ..motor.geometria import Polilinea
        sup = Polilinea(tuple(map(tuple, p.superficie)))
        for i, c in enumerate(p.cargas_puntuales):
            px, py = self._a_px(c["x"], sup.y_en(c["x"]))
            texto = self._texto_carga("puntual", c)
            w, hh = self._medida_texto(texto, FUENTE_NEGRITA)
            self._rotulos_carga[("puntual", i)] = self._colocador.colocar(
                candidatos(px, py - h.ALTO_FLECHA - 3 - hh / 2, w, hh))
        for i, c in enumerate(p.cargas_distribuidas):
            xs = [c["x_ini"]] + [x for x, _ in p.superficie if c["x_ini"] < x < c["x_fin"]] + [c["x_fin"]]
            ys = [self._a_px(x, sup.y_en(x))[1] - h.ALTO_BLOQUE for x in xs]
            x0, x1 = self._a_px(c["x_ini"], 0)[0], self._a_px(c["x_fin"], 0)[0]
            texto = self._texto_carga("distribuida", c)
            w, hh = self._medida_texto(texto, FUENTE_NEGRITA)
            self._rotulos_carga[("distribuida", i)] = self._colocador.colocar(
                candidatos((x0 + x1) / 2, min(ys) - 3 - hh / 2, w, hh))

    def _dibujar_cargas(self, p):
        from ..motor.geometria import Polilinea
        sup = Polilinea(tuple(map(tuple, p.superficie)))
        for i, c in enumerate(p.cargas_puntuales):
            px, py = self._a_px(c["x"], sup.y_en(c["x"]))
            sel = self.sel_carga == ("puntual", i)
            if sel:
                self.create_line(px, py - h.ALTO_FLECHA, px, py, fill=self.tema.halo, width=9)
            self.create_line(px, py - h.ALTO_FLECHA, px, py - 1, fill=self.tema.carga, width=2.4, arrow="last")
            texto = self._texto_carga("puntual", c)
            r = self._rotulos_carga.get(("puntual", i)) or self._rect_ideal(texto, px, py - h.ALTO_FLECHA - 3)
            self._etiqueta(r, texto, self.tema.carga, FUENTE_NEGRITA)
        for i, c in enumerate(p.cargas_distribuidas):
            xs = [c["x_ini"]] + [x for x, _ in p.superficie if c["x_ini"] < x < c["x_fin"]] + [c["x_fin"]]
            base = [self._a_px(x, sup.y_en(x)) for x in xs]
            arriba = [(x, y - h.ALTO_BLOQUE) for x, y in base]
            poly = [q for pt in base + list(reversed(arriba)) for q in pt]
            self.create_polygon(*poly, fill=self.tema.bloque_relleno, outline=self.tema.bloque, width=1.5)
            if self.sel_carga == ("distribuida", i):
                self.create_line(*poly, *poly[:2], fill=estilo.VERDE_OSC, width=3)
            x0, x1 = base[0][0], base[-1][0]
            n = max(2, int((x1 - x0) // 26))
            for k in range(n + 1):
                px = x0 + (x1 - x0) * k / n
                xm, _ = self.vista.a_mundo(px, 0)
                _, py = self._a_px(xm, sup.y_en(min(max(xm, c["x_ini"]), c["x_fin"])))
                self.create_line(px, py - h.ALTO_BLOQUE, px, py - 1, fill=self.tema.bloque, width=1.4, arrow="last")
            texto = self._texto_carga("distribuida", c)
            r = self._rotulos_carga.get(("distribuida", i)) or self._rect_ideal(texto, (x0 + x1) / 2,
                                                                               min(y for _, y in arriba) - 3)
            self._etiqueta(r, texto, self.tema.bloque, FUENTE_NEGRITA)

    def _dibujar_vertices(self, p):
        if not self.vertices_visibles:
            return
        for ref, pts in h.lineas(p):
            for i, (x, y) in enumerate(pts):
                px, py = self._a_px(x, y)
                sel = ref == self.sel_ref and i == self.sel_punto
                r = 5.5 if sel else 3.5
                self.create_rectangle(px - r, py - r, px + r, py + r, fill=estilo.VERDE if sel else self.tema.vertice,
                                      outline=estilo.VERDE_OSC if sel else self.tema.trazo, width=1.6 if sel else 1.2)

    def _dibujar_extra(self, _p):
        """Gancho para lo que dibuja una subclase (línea en trazado, etc.)."""

    # ------------------------------------------------------------------ leyenda de materiales
    def materiales_usados(self, p) -> list:
        """Materiales que usa algún estrato, en orden de aparición (de arriba hacia abajo) y sin repetir."""
        vistos, usados = set(), []
        for i in p.asignacion:
            if i not in vistos and isinstance(i, int) and 0 <= i < len(p.materiales):
                vistos.add(i)
                usados.append(p.materiales[i])
        return usados

    ANCHO_MUESTRA, ALTO_MUESTRA, ALTO_FILA = 28, 16, 22

    def _geometria_leyenda(self, p):
        """((x0, y0, x1, y1), materiales) de la leyenda, o None si no hay materiales usados."""
        mats = self.materiales_usados(p)
        if not mats:
            return None
        textos = [self._medida_texto(m.nombre, FUENTE)[0] for m in mats]
        w = 10 + self.ANCHO_MUESTRA + 8 + max(textos) + 10
        alto = 6 + self.ALTO_FILA * len(mats) + 2
        x0, y0 = 28.0, self.vista.alto - 26 - alto
        return (x0, y0, x0 + w, y0 + alto), mats

    def _dibujar_leyenda(self, p):
        """Tarjeta semitransparente en la esquina inferior izquierda: una muestra y el nombre de cada material usado."""
        g = self._geometria_leyenda(p)
        if g is None:
            return
        (x0, y0, x1, y1), mats = g
        w, alto = x1 - x0, y1 - y0
        t = self.tema
        ancho_m, alto_m, fila = self.ANCHO_MUESTRA, self.ALTO_MUESTRA, self.ALTO_FILA
        self.create_rectangle(x0, y0, x0 + w, y0 + alto, fill=t.tarjeta_dibujo, outline=t.borde, stipple="gray75")
        for k, m in enumerate(mats):
            ym = y0 + 6 + fila * k + (fila - alto_m) / 2
            xm = x0 + 10
            self.create_rectangle(xm, ym, xm + ancho_m, ym + alto_m, fill=m.color, outline=t.linea_contacto, width=1)
            if m.trama != "ninguna":
                self.create_trama(xm, ym, xm + ancho_m, ym, xm + ancho_m, ym + alto_m, xm, ym + alto_m,
                                  trama=m.trama, tinta=t.tinta_trama, alfa=t.alfa_trama)
            self.create_text(xm + ancho_m + 8, ym + alto_m / 2, text=m.nombre, anchor="w", fill=t.texto_dibujo,
                             font=FUENTE)

    def _dibujar_problemas(self, p):
        msgs = p.problemas()
        if not msgs:
            return
        texto = "\n".join(textwrap.wrap("Modelo no válido: " + msgs[0], 78)[:3])
        item = {"c": [12, 12], "text": texto, "font": FUENTE, "anchor": "nw"}
        caja = self._caja_texto(item)
        self.create_rectangle(8, 8, 8 + caja.width() + 14, 8 + caja.height() + 8, fill=self.tema.nocumple[1],
                              outline=self.tema.nocumple[2])
        self.create_text(15, 12, text=texto, anchor="nw", fill=self.tema.nocumple[0], font=FUENTE)


class LienzoTalud(LienzoModelo):
    """Lienzo editable: selección, arrastre de vértices, trazado de líneas y colocación de cargas."""

    HERRAMIENTAS = ("seleccionar", "superficie", "contacto", "freatico", "carga_puntual", "carga_distribuida")
    AYUDA = {
        "seleccionar": "Clic: elegir. Arrastrar: mover. Supr: borrar. Clic derecho: menú.",
        "superficie": "Puntos de izquierda a derecha. Enter: terminar. Esc: cancelar.",
        "contacto": "Puntos de izquierda a derecha. Enter: terminar. Esc: cancelar.",
        "freatico": "Puntos de izquierda a derecha. Enter: terminar. Esc: cancelar.",
        "carga_puntual": "Clic en el terreno: carga puntual. P: Definir > Cargas.",
        "carga_distribuida": "Clic en el inicio y en el fin de la carga. q: Definir > Cargas.",
    }

    def __init__(self, documento, mensaje=None):
        super().__init__(documento, mensaje)
        self.vertices_visibles = True
        self.herramienta = "seleccionar"
        self.ajuste = True
        self.trazado = h.Trazado()
        self._cursor: tuple[float, float] | None = None
        self._x_ini_carga: float | None = None
        self._arrastre = None
        self._preguntar = mensajes.askyesno
        # Callbacks (opcionales)
        self.al_seleccionar = None             # (ref, indice) al seleccionar una línea o un vértice
        self.al_seleccionar_estrato = None     # (estrato)
        self.al_seleccionar_carga = None       # (("puntual"|"distribuida", i))
        self.al_cambiar_herramienta = None     # (nombre)
        self.al_definir = None                 # (ventana, dato) para abrir una ventana de definición
        self.bind("<Button-1>", self._presionar)
        self.bind("<Motion>", self._mover_cursor)
        self.bind("<B1-Motion>", self._arrastrar)
        self.bind("<ButtonRelease-1>", self._soltar)
        self.bind("<Double-Button-1>", self._doble_clic)
        self.bind("<Key>", self._tecla)

    # ------------------------------------------------------------------ propiedades
    @property
    def paso(self) -> float:
        """Paso de la grilla (m): también es el del ajuste del mouse."""
        return self.paso_grilla

    @paso.setter
    def paso(self, v: float):
        self.paso_grilla = v

    def _punto_mundo(self, ev) -> tuple[float, float]:
        x, y = self.vista.a_mundo(ev.x, ev.y)
        if self.ajuste:
            x, y = ajustar_a_grilla(x, self.paso), ajustar_a_grilla(y, self.paso)
        return round(x, 6), round(y, 6)

    def _editar(self, descripcion: str, fn, fusionar: bool = False) -> bool:
        try:
            self.documento.editar(descripcion, fn, fusionar=fusionar)
        except ValueError as e:
            self.mensaje(str(e))
            return False
        return True

    # ------------------------------------------------------------------ herramienta activa
    def set_herramienta(self, nombre: str):
        if nombre not in self.HERRAMIENTAS:
            raise ValueError(f"herramienta desconocida: {nombre}")
        self.herramienta = nombre
        self.cancelar_trazado(redibujar=False)
        self.setCursor(Qt.CursorShape.ArrowCursor if nombre == "seleccionar" else Qt.CursorShape.CrossCursor)
        if self.al_cambiar_herramienta:
            self.al_cambiar_herramienta(nombre)
        self.redibujar()

    def cancelar_trazado(self, redibujar: bool = True):
        self.trazado.limpiar()
        self._x_ini_carga = None
        if redibujar:
            self.redibujar()

    # ------------------------------------------------------------------ selección
    def seleccionar(self, ref=None, punto: int | None = None, carga=None, estrato: int | None = None,
                    notificar: bool = True):
        self.sel_ref, self.sel_punto, self.sel_carga, self.estrato_sel = ref, punto, carga, estrato
        self.redibujar()
        if not notificar:
            return
        if carga is not None:
            if self.al_seleccionar_carga:
                self.al_seleccionar_carga(carga)
        elif estrato is not None:
            if self.al_seleccionar_estrato:
                self.al_seleccionar_estrato(estrato)
        elif self.al_seleccionar:
            self.al_seleccionar(ref, punto)

    # ------------------------------------------------------------------ eventos del mouse
    def _presionar(self, ev):
        self.documento.cortar_fusion()
        if self.herramienta != "seleccionar":
            self._presionar_dibujo(ev)
            return
        p, v = self.documento.proyecto, self.vista
        hit = h.punto_mas_cercano(p, v, ev.x, ev.y, TOL_VERTICE)
        if hit:
            self.seleccionar(ref=hit[0], punto=hit[1])
            self._arrastre = ("punto", hit)
            return
        carga = h.carga_mas_cercana(p, v, ev.x, ev.y, TOL_LINEA)
        if carga:
            x, _ = v.a_mundo(ev.x, ev.y)
            tipo, i = carga
            c = p.cargas_puntuales[i] if tipo == "puntual" else p.cargas_distribuidas[i]
            self.seleccionar(carga=carga)
            self._arrastre = ("carga", carga, x, dict(c))
            return
        seg = h.segmento_mas_cercano(p, v, ev.x, ev.y, TOL_LINEA)
        if seg:
            self.seleccionar(ref=seg[0])
            return
        self.seleccionar(estrato=h.estrato_en_punto(p, v, ev.x, ev.y))

    def _arrastrar(self, ev):
        if self._arrastre is None:
            return
        if self._arrastre[0] == "punto":
            ref, i = self._arrastre[1]
            x, y = self._punto_mundo(ev)
            self._editar("Mover punto", lambda p: p.mover_punto(ref, i, x, y), fusionar=True)
            return
        _, (tipo, i), x0, original = self._arrastre
        x, _ = self.vista.a_mundo(ev.x, ev.y)
        if self.ajuste:
            x = ajustar_a_grilla(x, self.paso)
            x0 = ajustar_a_grilla(x0, self.paso)
        dx = x - x0

        def mover(p):
            sup = p.superficie
            lo, hi = sup[0][0], sup[-1][0]
            if tipo == "puntual":
                p.cargas_puntuales[i]["x"] = round(min(max(original["x"] + dx, lo), hi), 6)
            else:
                ancho = original["x_fin"] - original["x_ini"]
                a = min(max(original["x_ini"] + dx, lo), hi - ancho)
                p.cargas_distribuidas[i]["x_ini"] = round(a, 6)
                p.cargas_distribuidas[i]["x_fin"] = round(a + ancho, 6)

        self._editar("Mover carga", mover, fusionar=True)

    def _soltar(self, _ev):
        self._arrastre = None
        self.documento.cortar_fusion()

    def _mover_cursor(self, ev):
        if self.trazado.puntos or self._x_ini_carga is not None:
            self._cursor = self._punto_mundo(ev)
            self.redibujar()

    def _clic_derecho(self, ev):
        if self.herramienta == "seleccionar":
            super()._clic_derecho(ev)
            return
        if self.trazado.puntos or self._x_ini_carga is not None:
            self.cancelar_trazado()
        else:
            self.set_herramienta("seleccionar")

    def _doble_clic(self, ev):
        if self.herramienta in ("superficie", "contacto", "freatico"):
            self.terminar_trazado()
            return
        if self.herramienta != "seleccionar" or self.sel_ref is None:
            return
        p, v = self.documento.proyecto, self.vista
        if h.punto_mas_cercano(p, v, ev.x, ev.y, TOL_VERTICE):
            return
        seg = h.segmento_mas_cercano(p, v, ev.x, ev.y, TOL_LINEA, solo_ref=self.sel_ref)
        if seg is None:
            return
        ref, i, (x, y) = seg
        self.insertar_vertice(ref, i, x, y)

    # ------------------------------------------------------------------ menú del clic derecho
    def menu_contextual(self, ev) -> list:
        """Según lo que haya bajo el cursor (vértice, carga, línea o estrato); lo elegido queda seleccionado."""
        p, v = self.documento.proyecto, self.vista
        definir = self.al_definir
        entradas: list = []
        vertice = h.punto_mas_cercano(p, v, ev.x, ev.y, TOL_VERTICE)
        carga = None if vertice else h.carga_mas_cercana(p, v, ev.x, ev.y, TOL_LINEA)
        segmento = None if vertice or carga else h.segmento_mas_cercano(p, v, ev.x, ev.y, TOL_LINEA)
        if vertice:
            self.seleccionar(ref=vertice[0], punto=vertice[1])
            entradas.append(("Borrar punto", self.borrar_seleccion))
        elif carga:
            self.seleccionar(carga=carga)
            if definir:
                entradas.append(("Editar cargas...", lambda: definir("cargas", carga)))
            entradas.append(("Borrar carga", self.borrar_seleccion))
        elif segmento:
            ref, i, (x, y) = segmento
            self.seleccionar(ref=ref)
            entradas.append(("Insertar vértice aquí", lambda: self.insertar_vertice(ref, i, x, y)))
            if ref[0] != "superficie":
                entradas.append(("Borrar línea", lambda: self.borrar_linea(ref)))
        else:
            e = h.estrato_en_punto(p, v, ev.x, ev.y)
            if e is not None:
                self.seleccionar(estrato=e)
                actual = p.asignacion[e]
                materiales = [(f"{m.nombre}{' (actual)' if i == actual else ''}",
                               lambda i=i: self._editar("Asignar material", lambda q: q.asignar_material(e, i)))
                              for i, m in enumerate(p.materiales)]
                entradas.append((f"Material del estrato {e + 1}", materiales))
                if definir:
                    entradas.append(("Definir materiales...", lambda: definir("materiales", actual)))
                    entradas.append(("Asignar estratos...", lambda: definir("estratos", e)))
        if entradas:
            entradas.append(None)
        return entradas + super().menu_contextual(ev)

    def insertar_vertice(self, ref, segmento: int, x: float, y: float) -> None:
        if self._editar("Insertar punto", lambda q: q.insertar_punto(ref, segmento + 1, round(x, 3), round(y, 3))):
            self.seleccionar(ref=ref, punto=segmento + 1)

    def borrar_linea(self, ref) -> None:
        if ref[0] == "contacto":
            ok = self._editar("Borrar contacto", lambda p: p.borrar_contacto(ref[1]))
        elif ref[0] == "freatico":
            ok = self._editar("Borrar nivel freático", lambda p: p.poner_freatico(None))
        else:
            return
        if ok:
            self.seleccionar()

    # ------------------------------------------------------------------ dibujo con el mouse
    def _presionar_dibujo(self, ev):
        x, y = self._punto_mundo(ev)
        if self.herramienta in ("superficie", "contacto", "freatico"):
            try:
                self.trazado.agregar(x, y)
            except ValueError as e:
                self.mensaje(str(e))
                return
            self._cursor = (x, y)
            self.redibujar()
        elif self.herramienta == "carga_puntual":
            self._editar("Agregar carga puntual", lambda p: p.agregar_carga_puntual(x, 10.0))
        elif self.herramienta == "carga_distribuida":
            if self._x_ini_carga is None:
                self._x_ini_carga = x
                self._cursor = (x, y)
                self.redibujar()
                return
            a, b = sorted((self._x_ini_carga, x))
            if self._editar("Agregar carga distribuida", lambda p: p.agregar_carga_distribuida(a, b, 5.0)):
                self.cancelar_trazado()

    def terminar_trazado(self):
        t = self.trazado
        if not t.listo():
            self.mensaje("Se necesitan al menos 2 puntos.")
            return
        pts = [list(q) for q in t.puntos]
        herr = self.herramienta
        if herr == "superficie":
            if not self._preguntar("Reemplazar superficie",
                                   "Se reemplazará la superficie actual del terreno. ¿Desea continuar?", parent=self):
                self.cancelar_trazado()
                return
            ok = self._editar("Dibujar superficie", lambda p: p.poner_superficie(pts))
            nuevo = ("superficie",) if ok else None
        elif herr == "contacto":
            res = []
            ok = self._editar("Dibujar contacto", lambda p: res.append(p.agregar_contacto(pts)))
            nuevo = ("contacto", res[0]) if ok else None
        else:
            ok = self._editar("Dibujar nivel freático", lambda p: p.poner_freatico(pts))
            nuevo = ("freatico",) if ok else None
        if not ok:
            return
        self.trazado.limpiar()
        self.set_herramienta("seleccionar")
        self.seleccionar(ref=nuevo)

    # ------------------------------------------------------------------ teclado
    def _tecla(self, ev):
        k = ev.tecla
        if k in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if self.herramienta in ("superficie", "contacto", "freatico"):
                self.terminar_trazado()
        elif k == Qt.Key.Key_Escape:
            if self.trazado.puntos or self._x_ini_carga is not None:
                self.cancelar_trazado()
            elif self.herramienta != "seleccionar":
                self.set_herramienta("seleccionar")
            else:
                self.seleccionar()
        elif k == Qt.Key.Key_Delete and self.herramienta == "seleccionar":
            self.borrar_seleccion()

    def borrar_seleccion(self):
        if self.sel_punto is not None and self.sel_ref is not None:
            ref, i = self.sel_ref, self.sel_punto
            if self._editar("Borrar punto", lambda p: p.borrar_punto(ref, i)):
                self.seleccionar(ref=ref)
        elif self.sel_carga is not None:
            tipo, i = self.sel_carga
            fn = (lambda p: p.borrar_carga_puntual(i)) if tipo == "puntual" else (
                lambda p: p.borrar_carga_distribuida(i))
            if self._editar("Borrar carga", fn):
                self.seleccionar()

    # ------------------------------------------------------------------ dibujo del trazado
    def _dibujar_extra(self, _p):
        if self.trazado.puntos:
            pts = list(self.trazado.puntos)
            t = self.tema
            color = {"superficie": t.trazo, "contacto": t.linea_contacto, "freatico": t.agua}.get(self.herramienta, t.trazo)
            if self._cursor is not None:
                pts = pts + [self._cursor]
            if len(pts) >= 2:
                self.create_line(*self._pts(pts), fill=color, width=2, dash=(6, 4))
            for x, y in self.trazado.puntos:
                px, py = self._a_px(x, y)
                self.create_rectangle(px - 4, py - 4, px + 4, py + 4, fill=estilo.VERDE, outline=estilo.VERDE_OSC,
                                      width=1.5)
        elif self._x_ini_carga is not None:
            px, _ = self._a_px(self._x_ini_carga, 0)
            self.create_line(px, 0, px, self.vista.alto, fill=self.tema.bloque, width=1.5, dash=(5, 4))
            if self._cursor is not None:
                qx, _ = self._a_px(self._cursor[0], 0)
                self.create_line(qx, 0, qx, self.vista.alto, fill=self.tema.bloque, width=1.5, dash=(5, 4))


