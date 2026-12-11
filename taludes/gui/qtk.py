"""Piezas de interfaz sobre PySide6 (Qt).

Para conservar sin cambios la lógica de dibujo y de resultados ya validada, este módulo ofrece en Qt los mismos
métodos que usaba la versión Tkinter:
  Lienzo   — lienzo de dibujo (create_line, create_text, …, etiquetas, eventos del mouse), pintado con QPainter
             con antialiasing.
  Texto    — cuadro de resultados con texto enriquecido (etiquetas de color y tablas HTML).
  Arbol    — tabla de filas seleccionables (QTreeWidget) con la interfaz de ttk.Treeview.
  Var      — variable observable enlazada a campos de edición, combos y casillas.
  Combo, Etiqueta, Boton, Casilla — controles con configure(…) como en Tk.
  mensajes — cuadros de diálogo (información, aviso, error, sí/no) y diálogos de archivo.
"""

from __future__ import annotations

import html
import math
from typing import Callable

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFileDialog, QHeaderView, QLabel, QLineEdit, QMessageBox,
                               QPushButton, QTextBrowser, QTreeWidget, QTreeWidgetItem, QWidget)

from . import tema as _tema

COLOR_FILA = {"cumple": ("#145a32", "#e9f7ef"), "nocumple": ("#922b21", "#fdecea"), "aviso": ("#7e5109", "#fef5e7"),
              "total": ("#333333", "#eeeeee"), "sel": ("#000000", "#fff3c4")}


# =============================================================================================== utilidades
def qcolor(c: str | None, alfa: float = 1.0) -> QColor | None:
    if not c:
        return None
    q = QColor(c)
    if alfa < 1.0:
        q.setAlphaF(alfa)
    return q


def qfont(f) -> QFont:
    """('Segoe UI', 9, 'bold') → QFont. El tamaño de Tk está en puntos."""
    if f is None:
        f = ("Segoe UI", 9)
    if isinstance(f, QFont):
        return f
    familia, tam = f[0], f[1] if len(f) > 1 else 9
    estilo = " ".join(f[2:]) if len(f) > 2 else ""
    q = QFont(familia)
    q.setPointSizeF(abs(float(tam)))
    q.setBold("bold" in estilo)
    q.setItalic("italic" in estilo)
    return q


def _aplanar(coords) -> list[float]:
    out: list[float] = []
    for c in coords:
        if isinstance(c, (list, tuple)):
            out.extend(_aplanar(c))
        else:
            out.append(float(c))
    return out


def _tags(t) -> set[str]:
    if not t:
        return set()
    return {t} if isinstance(t, str) else set(t)


class Evento:
    def __init__(self, x: float = 0.0, y: float = 0.0, delta: int = 0, tecla: int = 0, texto: str = "",
                 modificadores=None):
        self.x, self.y, self.delta = x, y, delta
        self.tecla, self.texto = tecla, texto            # <Key>: código de Qt.Key y texto escrito
        self.modificadores = modificadores


# =============================================================================================== Lienzo
class Lienzo(QWidget):
    """Lienzo con la interfaz de tk.Canvas que usa el programa (subconjunto)."""

    def __init__(self, padre=None, fondo: str | None = None):
        super().__init__(padre)
        self._items: list[dict] = []
        self._sig = 0
        self._fondo = QColor(fondo) if fondo else None     # None: el fondo lo da el tema
        self.tema_fijo = None                              # Tema que se usa siempre (figuras en papel); None: el activo
        self._eventos: dict[str, list[Callable]] = {}
        self.marca_agua = True
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)     # recibe teclas (<Key>) tras un clic
        self.setMinimumSize(80, 60)

    @property
    def tema(self):
        """Tema con el que se dibuja: el fijo (figuras de la memoria, siempre claro) o el activo de la pantalla."""
        return self.tema_fijo or _tema.actual()

    # ---------------------------------------------------------------- tamaño y eventos
    def winfo_width(self) -> int:
        return self.width()

    def winfo_height(self) -> int:
        return self.height()

    def bind(self, evento: str, fn: Callable):
        self._eventos.setdefault(evento, []).append(fn)

    def _disparar(self, evento: str, ev: Evento):
        for fn in self._eventos.get(evento, []):
            fn(ev)

    def resizeEvent(self, e):  # noqa: N802
        super().resizeEvent(e)
        self._disparar("<Configure>", Evento())

    def mouseMoveEvent(self, e):  # noqa: N802
        p = e.position()
        ev = Evento(p.x(), p.y(), modificadores=e.modifiers())
        self._disparar("<Motion>", ev)
        if e.buttons() & Qt.MouseButton.LeftButton:
            self._disparar("<B1-Motion>", ev)
        if e.buttons() & Qt.MouseButton.MiddleButton:
            self._disparar("<B2-Motion>", ev)

    def leaveEvent(self, e):  # noqa: N802
        self._disparar("<Leave>", Evento())

    _BOTONES = {Qt.MouseButton.LeftButton: "1", Qt.MouseButton.MiddleButton: "2", Qt.MouseButton.RightButton: "3"}

    def mousePressEvent(self, e):  # noqa: N802
        n = self._BOTONES.get(e.button())
        if n is None:
            return
        self.setFocus()
        p = e.position()
        self._disparar(f"<Button-{n}>" if n != "2" else "<ButtonPress-2>",
                       Evento(p.x(), p.y(), modificadores=e.modifiers()))

    def mouseReleaseEvent(self, e):  # noqa: N802
        n = self._BOTONES.get(e.button())
        if n is None:
            return
        p = e.position()
        self._disparar(f"<ButtonRelease-{n}>", Evento(p.x(), p.y(), modificadores=e.modifiers()))

    def mouseDoubleClickEvent(self, e):  # noqa: N802
        if e.button() == Qt.MouseButton.LeftButton:
            p = e.position()
            self._disparar("<Double-Button-1>", Evento(p.x(), p.y(), modificadores=e.modifiers()))

    def wheelEvent(self, e):  # noqa: N802
        p = e.position()
        self._disparar("<MouseWheel>", Evento(p.x(), p.y(), delta=e.angleDelta().y(), modificadores=e.modifiers()))
        e.accept()

    def keyPressEvent(self, e):  # noqa: N802
        if not self._eventos.get("<Key>"):
            super().keyPressEvent(e)
            return
        self._disparar("<Key>", Evento(tecla=e.key(), texto=e.text(), modificadores=e.modifiers()))

    # ---------------------------------------------------------------- elementos
    def _nuevo(self, tipo: str, coords, opts: dict) -> int:
        self._sig += 1
        item = {"id": self._sig, "tipo": tipo, "c": _aplanar(coords), "tags": _tags(opts.pop("tags", None)), **opts}
        self._items.append(item)
        self.update()
        return self._sig

    def create_line(self, *coords, **o) -> int:
        return self._nuevo("linea", coords, o)

    def create_rectangle(self, *coords, **o) -> int:
        return self._nuevo("rect", coords, o)

    def create_oval(self, *coords, **o) -> int:
        return self._nuevo("ovalo", coords, o)

    def create_polygon(self, *coords, **o) -> int:
        o.setdefault("fill", "black")
        return self._nuevo("poligono", coords, o)

    def create_text(self, x, y, **o) -> int:
        return self._nuevo("texto", (x, y), o)

    def delete(self, *quien):
        if not quien or "all" in quien:
            self._items.clear()
        else:
            quitar = set(quien)
            self._items = [it for it in self._items if not (it["tags"] & quitar) and it["id"] not in quitar]
        self.update()

    def gettags(self, ident: int) -> tuple:
        for it in self._items:
            if it["id"] == ident:
                return tuple(it["tags"])
        return ()

    def find_overlapping(self, x0, y0, x1, y1) -> tuple:
        r = QRectF(min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0))
        return tuple(it["id"] for it in self._items if self._caja(it).intersects(r))

    def _caja(self, it) -> QRectF:
        c = it["c"]
        if it["tipo"] == "texto":
            return self._caja_texto(it)
        xs, ys = c[0::2], c[1::2]
        a = it.get("width", 1) or 1
        return QRectF(min(xs) - a, min(ys) - a, max(xs) - min(xs) + 2 * a, max(ys) - min(ys) + 2 * a)

    # ---------------------------------------------------------------- dibujo
    def paintEvent(self, e):  # noqa: N802
        p = QPainter(self)
        self._pintar_todo(p)
        p.end()

    def _pintar_todo(self, p: QPainter, marca_agua: bool = True):
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        p.fillRect(QRectF(0, 0, self.width(), self.height()), self._fondo or QColor(self.tema.lienzo))
        if marca_agua:
            self._pintar_marca_agua(p)
        for it in self._items:
            try:
                getattr(self, "_pintar_" + it["tipo"])(p, it)
            except (ValueError, IndexError, ZeroDivisionError, OverflowError):
                continue

    def exportar_png(self, ruta: str, escala: float = 2.5, marca_agua: bool = False) -> str:
        """Guarda el dibujo actual en PNG a mayor resolución (para la memoria de cálculo)."""
        from PySide6.QtGui import QImage
        img = QImage(int(self.width() * escala), int(self.height() * escala), QImage.Format.Format_ARGB32)
        # Misma resolución lógica que la pantalla: así los textos (en puntos) se miden y se dibujan igual que en
        # el lienzo; la mayor nitidez la da la escala del pintor
        img.setDotsPerMeterX(int(self.logicalDpiX() / 0.0254))
        img.setDotsPerMeterY(int(self.logicalDpiY() / 0.0254))
        p = QPainter(img)
        p.scale(escala, escala)
        self._pintar_todo(p, marca_agua)
        p.end()
        img.save(ruta)
        return ruta

    _marca_agua = None  # QPixmap compartido (isotipo de COTA CERO muy tenue)

    def _pintar_marca_agua(self, p: QPainter):
        if not self.marca_agua:
            return
        if Lienzo._marca_agua is None:
            from pathlib import Path
            from PySide6.QtGui import QPixmap
            Lienzo._marca_agua = QPixmap(str(Path(__file__).parent / "recursos" / "marca_agua.png"))
        pm = Lienzo._marca_agua
        if pm.isNull():
            return
        lado = int(min(self.width(), self.height()) * 0.55)
        if lado < 60:
            return
        x, y = (self.width() - lado) // 2, (self.height() - lado) // 2
        p.drawPixmap(QRectF(x, y, lado, lado), pm, QRectF(pm.rect()))

    @staticmethod
    def _pluma(color, ancho=1.0, dash=None) -> QPen:
        q = qcolor(color)
        if q is None:
            return QPen(Qt.PenStyle.NoPen)
        pen = QPen(q, max(float(ancho), 0.6))
        pen.setCapStyle(Qt.PenCapStyle.FlatCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        if dash:
            w = max(float(ancho), 1.0)
            pen.setDashPattern([max(d / w, 0.1) for d in dash])
        return pen

    @staticmethod
    def _brocha(color, stipple=None) -> QBrush:
        alfa = {"gray75": 0.75, "gray50": 0.5, "gray25": 0.3, "gray12": 0.18}.get(stipple or "", 1.0)
        q = qcolor(color, alfa)
        return QBrush(q) if q is not None else QBrush(Qt.BrushStyle.NoBrush)

    def _pintar_linea(self, p: QPainter, it):
        c = it["c"]
        pts = [QPointF(c[i], c[i + 1]) for i in range(0, len(c) - 1, 2)]
        if len(pts) < 2:
            return
        color, ancho = it.get("fill", "black"), it.get("width", 1)
        p.setPen(self._pluma(color, ancho, it.get("dash")))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPolyline(QPolygonF(pts))
        flecha = it.get("arrow")
        if flecha in ("first", "both"):
            self._flecha(p, pts[1], pts[0], color, ancho)
        if flecha in ("last", "both"):
            self._flecha(p, pts[-2], pts[-1], color, ancho)

    def _flecha(self, p: QPainter, desde: QPointF, hacia: QPointF, color, ancho):
        dx, dy = hacia.x() - desde.x(), hacia.y() - desde.y()
        L = math.hypot(dx, dy)
        if L < 1e-9:
            return
        ux, uy = dx / L, dy / L
        largo, medio = 8 + ancho, 3.5 + ancho / 2
        base = QPointF(hacia.x() - ux * largo, hacia.y() - uy * largo)
        tri = QPolygonF([hacia, QPointF(base.x() - uy * medio, base.y() + ux * medio),
                         QPointF(base.x() + uy * medio, base.y() - ux * medio)])
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(qcolor(color)))
        p.drawPolygon(tri)

    def _pintar_rect(self, p: QPainter, it):
        x0, y0, x1, y1 = it["c"][:4]
        p.setPen(self._pluma(it.get("outline", "black"), it.get("width", 1), it.get("dash")))
        p.setBrush(self._brocha(it.get("fill"), it.get("stipple")))
        p.drawRect(QRectF(min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0)))

    def _pintar_ovalo(self, p: QPainter, it):
        x0, y0, x1, y1 = it["c"][:4]
        p.setPen(self._pluma(it.get("outline", "black"), it.get("width", 1)))
        p.setBrush(self._brocha(it.get("fill"), it.get("stipple")))
        p.drawEllipse(QRectF(min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0)))

    def _pintar_poligono(self, p: QPainter, it):
        c = it["c"]
        pts = QPolygonF([QPointF(c[i], c[i + 1]) for i in range(0, len(c) - 1, 2)])
        p.setPen(self._pluma(it.get("outline", ""), it.get("width", 1)))
        p.setBrush(self._brocha(it.get("fill"), it.get("stipple")))
        p.drawPolygon(pts)

    # Texto: el punto (x, y) es el ancla ('nw', 'n', 'center', …) del bloque de texto, como en Tk
    _ANCLA = {"nw": (0, 0), "n": (0.5, 0), "ne": (1, 0), "w": (0, 0.5), "center": (0.5, 0.5), "e": (1, 0.5),
              "sw": (0, 1), "s": (0.5, 1), "se": (1, 1)}

    def _medir(self, it) -> tuple[QFont, float, float, Qt.AlignmentFlag]:
        f = qfont(it.get("font"))
        fm = QFontMetricsF(f)
        texto = str(it.get("text", ""))
        lineas = texto.split("\n")
        w = max((fm.horizontalAdvance(l) for l in lineas), default=0.0)
        h = fm.lineSpacing() * len(lineas)
        just = it.get("justify")
        ancla = it.get("anchor", "center")
        if just == "right" or (just is None and ancla in ("ne", "e", "se") and len(lineas) > 1):
            al = Qt.AlignmentFlag.AlignRight
        elif just == "center" or (just is None and ancla in ("n", "s", "center")):
            al = Qt.AlignmentFlag.AlignHCenter
        else:
            al = Qt.AlignmentFlag.AlignLeft
        return f, w, h, al

    def _caja_texto(self, it) -> QRectF:
        _, w, h, _ = self._medir(it)
        fx, fy = self._ANCLA.get(it.get("anchor", "center"), (0.5, 0.5))
        x, y = it["c"][:2]
        return QRectF(x - fx * w, y - fy * h, w, h)

    def _pintar_texto(self, p: QPainter, it):
        f, w, h, al = self._medir(it)
        fx, fy = self._ANCLA.get(it.get("anchor", "center"), (0.5, 0.5))
        x, y = it["c"][:2]
        p.save()
        p.translate(x, y)
        ang = it.get("angle", 0)
        if ang:
            p.rotate(-float(ang))
        p.setFont(f)
        p.setPen(QPen(qcolor(it.get("fill", "black")) or QColor("black")))
        p.drawText(QRectF(-fx * w, -fy * h, w + 1, h + 1), int(al | Qt.AlignmentFlag.AlignTop),
                   str(it.get("text", "")))
        p.restore()

    def imagen(self):
        """Captura del lienzo (QPixmap), para pruebas y para la memoria de cálculo."""
        return self.grab()


# =============================================================================================== Texto
class Texto(QTextBrowser):
    """Cuadro de resultados con la interfaz de tk.Text (insert con etiquetas) y tablas HTML incrustadas."""

    BASE = "font-family:Consolas,'Courier New',monospace; font-size:10pt;"

    def __init__(self, padre=None, fondo: str = "#fcfcfc"):
        super().__init__(padre)
        self.setOpenLinks(False)
        self.setStyleSheet(f"QTextBrowser {{ background:{fondo}; border:none; padding:6px; }}")
        self._seg: list[tuple] = []
        self._tags: dict[str, dict] = {}
        self._pendiente = False

    def tag_configure(self, tag: str, **o):
        self._tags.setdefault(tag, {}).update(o)

    def configure(self, **o):
        if o.get("state") == "disabled":
            self._render()

    def delete(self, *_):
        self._seg.clear()
        self._programar()

    def insert(self, _indice, texto: str, tag: str = ""):
        self._seg.append(("t", str(texto), tag or ""))
        self._programar()

    def insertar_tabla(self, columnas, filas):
        self._seg.append(("tabla", columnas, filas))
        self._programar()

    def get(self, *_) -> str:
        self._render()
        return self.toPlainText()

    def yview_moveto(self, f: float):
        self._render()
        sb = self.verticalScrollBar()
        sb.setValue(int(sb.maximum() * f))

    def _programar(self):
        if not self._pendiente:
            self._pendiente = True
            QTimer.singleShot(0, self._render)

    # ---------------------------------------------------------------- HTML
    def _estilo(self, tag: str) -> str:
        o = self._tags.get(tag, {})
        css = []
        if o.get("foreground"):
            css.append(f"color:{o['foreground']};")
        if o.get("background"):
            css.append(f"background-color:{o['background']};")
        if o.get("font"):
            f = o["font"]
            css.append(f"font-family:'{f[0]}'; font-size:{f[1]}pt;")
            if len(f) > 2 and "bold" in f[2]:
                css.append("font-weight:600;")
        return "".join(css)

    def _tabla_html(self, columnas, filas) -> str:
        al = {"w": "left", "e": "right", "center": "center"}
        h = ['<table cellspacing="0" cellpadding="4" border="1" style="border-collapse:collapse; '
             'border-color:#cccccc; margin-left:14px; margin-top:4px; margin-bottom:4px;">',
             '<tr style="background-color:#f1f1f1;">']
        for tit, ancho, a in columnas:
            h.append(f'<th width="{ancho}" align="center" style="font-family:\'Segoe UI\'; font-size:9pt; '
                     f'font-weight:600; color:#2b2b2b;">{html.escape(tit)}</th>')
        h.append("</tr>")
        for valores, tag in filas:
            fg, bg = COLOR_FILA.get(tag, ("#222222", "#ffffff"))
            h.append(f'<tr style="background-color:{bg}; color:{fg};">')
            for (tit, ancho, a), v in zip(columnas, valores):
                h.append(f'<td align="{al.get(a, "left")}" style="{self.BASE}">{html.escape(str(v))}</td>')
            h.append("</tr>")
        h.append("</table>")
        return "".join(h)

    def _render(self):
        self._pendiente = False
        partes, parrafo, margen = [], [], 0

        def cerrar():
            nonlocal parrafo, margen
            cuerpo = "".join(parrafo) or "&nbsp;"
            partes.append(f'<p style="margin:{margen}px 0 0 0; white-space:pre-wrap;">{cuerpo}</p>')
            parrafo, margen = [], 0

        for s in self._seg:
            if s[0] == "tabla":
                if parrafo:
                    cerrar()
                partes.append(self._tabla_html(s[1], s[2]))
                continue
            _, texto, tag = s
            lineas = texto.split("\n")
            for k, linea in enumerate(lineas):
                if linea:
                    o = self._tags.get(tag, {})
                    if o.get("spacing1"):
                        margen = max(margen, int(o["spacing1"]) + 4)
                    estilo = self._estilo(tag)
                    txt = html.escape(linea)
                    parrafo.append(f'<span style="{estilo}">{txt}</span>' if estilo else txt)
                if k < len(lineas) - 1:
                    cerrar()
        if parrafo:
            cerrar()
        barra = self.verticalScrollBar().value()
        self.setHtml(f'<body style="{self.BASE} color:#1d1d1f;">{"".join(partes)}</body>')
        self.verticalScrollBar().setValue(barra)


# =============================================================================================== Arbol
class Arbol(QTreeWidget):
    """Tabla con la interfaz de ttk.Treeview (heading, column, insert, delete, selection…)."""

    def __init__(self, padre=None, columnas=(), titulos=(), anchos=(), alineaciones=None, seleccion: str = "browse",
                 alto: int | None = None):
        super().__init__(padre)
        self._cols = list(columnas)
        self.setColumnCount(len(self._cols))
        self.setHeaderLabels(list(titulos) or self._cols)
        self.setRootIsDecorated(False)
        self.setUniformRowHeights(True)
        self.setAlternatingRowColors(True)
        self.setSelectionMode(QTreeWidget.SelectionMode.NoSelection if seleccion == "none"
                              else QTreeWidget.SelectionMode.SingleSelection)
        self.header().setStretchLastSection(True)
        self.header().setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        self._alin: dict[int, Qt.AlignmentFlag] = {}
        for k, w in enumerate(anchos):
            self.setColumnWidth(k, int(w * 1.15))
        for k in range(len(self._cols)):
            a = (alineaciones or {}).get(self._cols[k], "center")
            self._alin[k] = {"w": Qt.AlignmentFlag.AlignLeft, "e": Qt.AlignmentFlag.AlignRight}.get(
                a, Qt.AlignmentFlag.AlignHCenter) | Qt.AlignmentFlag.AlignVCenter
        self._items: dict[str, QTreeWidgetItem] = {}
        self._n = 0
        self._colores: dict[str, tuple] = {}
        if alto:
            self.setMinimumHeight(alto)

    def bind(self, evento: str, fn: Callable):
        if evento == "<<TreeviewSelect>>":
            self.itemSelectionChanged.connect(lambda: fn(None))

    def tag_configure(self, tag: str, background=None, foreground=None):
        self._colores[tag] = (foreground, background)

    def insert(self, _padre, _pos, iid: str | None = None, values=(), tags=()):
        self._n += 1
        iid = str(iid) if iid is not None else f"I{self._n:04d}"
        it = QTreeWidgetItem([str(v) for v in values])
        for k in range(len(values)):
            it.setTextAlignment(k, self._alin.get(k, Qt.AlignmentFlag.AlignCenter))
        for t in (tags if not isinstance(tags, str) else (tags,)):
            fg, bg = self._colores.get(t, (None, None))
            for k in range(len(values)):
                if fg:
                    it.setForeground(k, QColor(fg))
                if bg:
                    it.setBackground(k, QColor(bg))
        it.setData(0, Qt.ItemDataRole.UserRole, iid)
        self.addTopLevelItem(it)
        self._items[iid] = it
        return iid

    def get_children(self, *_) -> tuple:
        return tuple(self._items)

    def delete(self, *iids):
        self.blockSignals(True)
        for iid in iids:
            it = self._items.pop(iid, None)
            if it is not None:
                self.takeTopLevelItem(self.indexOfTopLevelItem(it))
        self.blockSignals(False)

    def selection_set(self, iid):
        it = self._items.get(str(iid))
        if it is not None:
            self.setCurrentItem(it)
            it.setSelected(True)

    def selection(self) -> tuple:
        return tuple(it.data(0, Qt.ItemDataRole.UserRole) for it in self.selectedItems())

    def item(self, iid, opcion="values"):
        it = self._items[str(iid)]
        return tuple(it.text(k) for k in range(self.columnCount()))

    def estirar_columnas(self, columna: int | None = None):
        """Columnas al ancho de su contenido y la indicada (o la última) ocupa el espacio restante."""
        h = self.header()
        h.setStretchLastSection(False)
        k_est = self.columnCount() - 1 if columna is None else columna
        for k in range(self.columnCount()):
            h.setSectionResizeMode(k, QHeaderView.ResizeMode.Stretch if k == k_est
                                   else QHeaderView.ResizeMode.ResizeToContents)

    def ajustar_columnas(self):
        self.header().resizeSections(QHeaderView.ResizeMode.ResizeToContents)


# =============================================================================================== variables y controles
class Var:
    """Variable observable (como tk.StringVar / tk.BooleanVar)."""

    def __init__(self, valor=""):
        self._v = valor
        self._trazas: list[Callable] = []
        self._widgets: list[Callable] = []

    def get(self):
        return self._v

    def set(self, v):
        if v == self._v:
            return
        self._v = v
        for w in list(self._widgets):
            w(v)
        for fn in list(self._trazas):
            fn()

    def _desde_widget(self, v):
        if v == self._v:
            return
        self._v = v
        for fn in list(self._trazas):
            fn()

    def trace_add(self, _modo, fn: Callable):
        self._trazas.append(lambda: fn())


class Entrada(QLineEdit):
    """Campo numérico enlazado a una Var (alineado a la derecha)."""

    def __init__(self, var: Var | None = None, ancho: int = 72, padre=None):
        super().__init__(padre)
        self.var = var or Var("")
        self.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.setFixedWidth(ancho)
        self.setText(str(self.var.get()))
        self.var._widgets.append(self._poner)
        self.textEdited.connect(self.var._desde_widget)

    def _poner(self, v):
        if self.text() != str(v):
            self.setText(str(v))

    def get(self) -> str:
        return self.text()

    def configure(self, state=None, **_):
        if state is not None:
            self.setEnabled(state != "disabled")


class Combo(QComboBox):
    """Lista desplegable con la interfaz de ttk.Combobox."""

    def __init__(self, valores=(), var: Var | None = None, ancho: int | None = None, padre=None):
        super().__init__(padre)
        self.var = var
        self._fn: list[Callable] = []
        self.addItems([str(v) for v in valores])
        if ancho:
            self.setMinimumWidth(ancho)
        self.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        if var is not None:
            self.set(var.get())
            var._widgets.append(self.set)
            self.currentTextChanged.connect(var._desde_widget)
        self.activated.connect(lambda _i: [fn(None) for fn in self._fn])

    def get(self) -> str:
        return self.currentText()

    def set(self, texto):
        texto = str(texto)
        i = self.findText(texto)
        self.blockSignals(True)
        if i < 0 and texto:
            self.addItem(texto)
            i = self.findText(texto)
        self.setCurrentIndex(i if texto else -1)
        self.blockSignals(False)
        if self.var is not None:
            self.var._desde_widget(self.currentText())

    def current(self, i: int | None = None) -> int:
        if i is not None:
            self.setCurrentIndex(i)
        return self.currentIndex()

    def configure(self, values=None, state=None, **_):
        if values is not None:
            actual = self.currentText()
            self.blockSignals(True)
            self.clear()
            self.addItems([str(v) for v in values])
            k = self.findText(actual)
            self.setCurrentIndex(k)
            self.blockSignals(False)
        if state is not None:
            self.setEnabled(state != "disabled")

    def bind(self, evento: str, fn: Callable):
        if evento == "<<ComboboxSelected>>":
            self._fn.append(fn)


class Etiqueta(QLabel):
    def __init__(self, texto: str = "", color: str | None = None, padre=None, negrita: bool = False,
                 ajuste: bool = True):
        super().__init__(texto, padre)
        self.setWordWrap(ajuste)
        self._color = color
        self._negrita = negrita
        self._estilo()

    def _estilo(self):
        css = []
        if self._color:
            css.append(f"color:{self._color};")
        if self._negrita:
            css.append("font-weight:600;")
        self.setStyleSheet("".join(css))

    def configure(self, text=None, foreground=None, **_):
        if text is not None:
            self.setText(text)
        if foreground is not None:
            self._color = foreground
            self._estilo()


class Boton(QPushButton):
    def __init__(self, texto: str, comando: Callable | None = None, padre=None, primario: bool = False):
        super().__init__(texto, padre)
        if comando:
            self.clicked.connect(lambda: comando())
        if primario:
            self.setProperty("primario", True)

    def configure(self, state=None, text=None, **_):
        if state is not None:
            self.setEnabled(state != "disabled")
        if text is not None:
            self.setText(text)


class Casilla(QCheckBox):
    """Casilla enlazada a una Var booleana; 'comando' se llama al cambiarla el usuario."""

    def __init__(self, texto: str, var: Var, comando: Callable | None = None, padre=None):
        super().__init__(texto, padre)
        self.var = var
        self.setChecked(bool(var.get()))
        var._widgets.append(lambda v: self.setChecked(bool(v)))
        self.toggled.connect(lambda v: var._desde_widget(bool(v)))
        if comando:
            self.clicked.connect(lambda _c: comando())

    def configure(self, state=None, **_):
        if state is not None:
            self.setEnabled(state != "disabled")


class Temporizador:
    """after / after_cancel de Tk sobre QTimer (recálculo diferido mientras se escribe)."""

    def after(self, ms: int, fn: Callable):
        t = QTimer(self if isinstance(self, QWidget) else None)
        t.setSingleShot(True)
        t.timeout.connect(fn)
        t.start(ms)
        return t

    @staticmethod
    def after_cancel(t):
        if t is not None:
            t.stop()


# =============================================================================================== diálogos
def _caja(icono, titulo, texto, parent, botones):
    """QMessageBox con los botones en español (no depende del idioma del sistema).

    `botones`: lista de (texto, rol, es_predeterminado). Devuelve el texto del botón pulsado.
    """
    caja = QMessageBox(icono, titulo, texto, QMessageBox.StandardButton.NoButton, parent)
    pulsados = {}
    for t, rol, pred in botones:
        b = caja.addButton(t, rol)
        pulsados[b] = t
        if pred:
            caja.setDefaultButton(b)
    caja.exec()
    return pulsados.get(caja.clickedButton())


class mensajes:  # noqa: N801  (espacio de nombres, como tkinter.messagebox)
    _ACEPTAR = ("Aceptar", QMessageBox.ButtonRole.AcceptRole, True)

    @staticmethod
    def showinfo(titulo, texto, parent=None):
        _caja(QMessageBox.Icon.Information, titulo, texto, parent, [mensajes._ACEPTAR])

    @staticmethod
    def showwarning(titulo, texto, parent=None):
        _caja(QMessageBox.Icon.Warning, titulo, texto, parent, [mensajes._ACEPTAR])

    @staticmethod
    def showerror(titulo, texto, parent=None):
        _caja(QMessageBox.Icon.Critical, titulo, texto, parent, [mensajes._ACEPTAR])

    @staticmethod
    def askyesno(titulo, texto, parent=None) -> bool:
        return _caja(QMessageBox.Icon.Question, titulo, texto, parent,
                     [("Sí", QMessageBox.ButtonRole.YesRole, False),
                      ("No", QMessageBox.ButtonRole.NoRole, True)]) == "Sí"

    @staticmethod
    def askokcancel(titulo, texto, parent=None) -> bool:
        return _caja(QMessageBox.Icon.Question, titulo, texto, parent,
                     [("Aceptar", QMessageBox.ButtonRole.AcceptRole, True),
                      ("Cancelar", QMessageBox.ButtonRole.RejectRole, False)]) == "Aceptar"

    @staticmethod
    def guardar(padre, titulo: str, filtro: str, nombre: str = "") -> str:
        ruta, _ = QFileDialog.getSaveFileName(padre, titulo, nombre, filtro)
        return ruta

    @staticmethod
    def abrir(padre, titulo: str, filtro: str) -> str:
        ruta, _ = QFileDialog.getOpenFileName(padre, titulo, "", filtro)
        return ruta


__all__ = ["Lienzo", "Texto", "Arbol", "Var", "Entrada", "Combo", "Etiqueta", "Boton", "Casilla", "Temporizador",
           "mensajes", "COLOR_FILA", "Evento", "Signal", "QPainterPath"]
