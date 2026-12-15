"""Modo Resultados: el panel derecho (veredicto, tarjetas, selectores y avisos), la vista central (círculo crítico o
mapa de FS) y las ventanas no modales del resumen completo y de la tabla de dovelas."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QFont
from PySide6.QtWidgets import (QButtonGroup, QComboBox, QDialog, QFrame, QGridLayout, QHBoxLayout, QHeaderView, QLabel,
                               QPushButton, QStackedWidget, QTableWidget, QVBoxLayout, QWidget)

from .. import avisos as _avisos, memoria, unidades
from ..calculo import CONDICIONES, METODOS
from ..formato import estado_color, estado_global, estado_texto, fs_texto, kh_texto, margen_texto, num, num_u
from . import estilo, marca, tema
from .lienzo_resultados import LienzoCirculoCritico, LienzoMapaFS
from .qtk import mensajes
from .tablas import crear_tabla, poner_celda

TEXTO_DESACTUALIZADO = "Resultados desactualizados: calcule de nuevo (F5)"
TEXTO_SIN_RESULTADOS = "Aún no hay resultados: calcule con F5"
SUGERENCIA_BORDE = "Conviene ampliar la grilla de centros o el rango de tangencias y volver a buscar."
VEREDICTO = {"cumple": "CUMPLE", "no cumple": "NO CUMPLE", "inestable": "INESTABLE", "sin resultado": "SIN RESULTADO"}
CAJA_ESTADO = {"cumple": "cumple", "no cumple": "nocumple", "inestable": "nocumple", "sin resultado": "info"}
VISTAS = (("circulo", "Círculo crítico"), ("mapa", "Mapa de FS"))
COLUMNAS_RESUMEN = ("Condición", "Método", "FS", "Mínimo", "Margen", "Estado", "k<sub>h</sub>", "Círculo crítico")
# encabezados con {fuerza} y {presion} según el sistema de unidades, y la magnitud de cada columna (None = sin unidad
# que convertir)
COLUMNAS_DOVELAS = ("n", "b (m)", "α (°)", "Δl (m)", "W ({fuerza})", "Q ({fuerza})", "c' ({presion})", "φ' (°)",
                    "u ({presion})", "Actuante", "Sismo", "Resistente", "m_α")
MAGNITUD_DOVELAS = (None, None, None, None, "fuerza", "fuerza", "presion", None, "presion", "fuerza", "fuerza",
                    "fuerza", None)
# columnas de más según el método: Janbu da la normal N; Spencer y Morgenstern-Price, N y las fuerzas entre dovelas
COLUMNAS_EXTRA = {"janbu": ("N ({fuerza})",), "spencer": ("N ({fuerza})", "E ({fuerza})", "X ({fuerza})"),
                  "mp": ("N ({fuerza})", "E ({fuerza})", "X ({fuerza})")}


def encabezados_dovelas(sistema: str, metodo: str | None = None) -> list[str]:
    et = unidades.etiquetas(sistema)
    return [t.format_map(et) for t in COLUMNAS_DOVELAS + COLUMNAS_EXTRA.get(metodo, ())]
NOMBRE_CONDICION = dict(CONDICIONES)
NOMBRE_METODO = dict(METODOS)


def _caja(texto: str, tipo: str) -> QLabel:
    e = QLabel(texto)
    e.setWordWrap(True)
    e.setTextFormat(Qt.TextFormat.RichText)
    estilo.poner_caja(e, tipo)
    return e


class TarjetaCondicion(QFrame):
    """Tarjeta de veredicto de una condición: estado global en grande, FS de cada método con su mínimo y margen, y kh."""

    def __init__(self, titulo: str):
        super().__init__()
        self.setObjectName("tarjeta")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 8, 10, 10)
        lay.setSpacing(5)
        cab = QHBoxLayout()
        self.etiqueta_titulo = QLabel(titulo)
        self.etiqueta_titulo.setProperty("titulo", "true")
        cab.addWidget(self.etiqueta_titulo)
        cab.addStretch(1)
        self.etiqueta_kh = estilo.etiqueta("")
        cab.addWidget(self.etiqueta_kh)
        lay.addLayout(cab)
        self.etiqueta_estado = QLabel("-")
        self.etiqueta_estado.setAlignment(Qt.AlignmentFlag.AlignCenter)
        f = QFont("Segoe UI", 20)
        f.setBold(True)
        self.etiqueta_estado.setFont(f)
        estilo.poner_caja(self.etiqueta_estado, "info")
        lay.addWidget(self.etiqueta_estado)
        self.lineas = {}
        self.zona_lineas = QVBoxLayout()
        self.zona_lineas.setSpacing(5)
        lay.addLayout(self.zona_lineas)

    def _preparar_lineas(self, claves: tuple) -> None:
        """Una línea por método calculado (se rehacen solo si cambia el conjunto de métodos)."""
        if tuple(self.lineas) == claves:
            return
        while self.zona_lineas.count():
            w = self.zona_lineas.takeAt(0).widget()
            if w is not None:
                w.deleteLater()
        self.lineas = {}
        for clave in claves:
            e = QLabel("")
            e.setTextFormat(Qt.TextFormat.RichText)
            e.setWordWrap(True)
            self.zona_lineas.addWidget(e)
            self.lineas[clave] = e

    def poner(self, estado: str, filas: dict, kh: float | None):
        """`filas`: {método: (nombre, fs, mínimo, margen, estado)}."""
        self._preparar_lineas(tuple(filas))
        self.etiqueta_estado.setText(VEREDICTO[estado])
        estilo.poner_caja(self.etiqueta_estado, CAJA_ESTADO[estado])
        self.etiqueta_kh.setText(f"k<sub>h</sub> = <b>{kh_texto(kh)}</b>")
        for clave, (nombre, fs, minimo, margen, est) in filas.items():
            self.lineas[clave].setText(f"<b>{nombre}</b>: FS = <b>{fs}</b> (mínimo {minimo}, margen {margen}) - "
                                       f"{estado_texto(est).lower()}")


class VentanaResultados(QDialog):
    """Ventana no modal y redimensionable (resumen completo y tabla de dovelas)."""

    def __init__(self, titulo: str, padre, ancho: int, alto: int):
        super().__init__(padre)
        self.setWindowTitle(titulo)
        self.setWindowFlags(Qt.WindowType.Window)
        self.setWindowIcon(marca.icono())
        self.setModal(False)
        self.resize(ancho, alto)
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(8, 8, 8, 8)
        self.lay.setSpacing(6)

    def mostrar(self):
        self.show()
        self.raise_()
        self.activateWindow()


def _cartel() -> QLabel:
    e = QLabel(TEXTO_SIN_RESULTADOS)
    e.setAlignment(Qt.AlignmentFlag.AlignCenter)
    e.setWordWrap(True)
    e.setFont(QFont("Segoe UI", 13))
    e.setProperty("nota", "true")
    return e


class PanelResultados(QWidget):
    def __init__(self, documento, mensaje, ventana=None):
        super().__init__(None)
        self.documento = documento
        self.mensaje = mensaje
        self._pedir_guardar = mensajes.guardar                 # se puede sustituir en las pruebas
        self._ultimo = None                                    # resultado que muestran las vistas
        self._unidades = "tonf"                                # sistema de unidades con que se llenaron las vistas
        self.al_ampliar = None                                 # () tras ampliar la grilla: lanza el cálculo
        self.al_vista = None                                   # () al cambiar entre círculo crítico y mapa
        self.vista_elegida = "circulo"
        self._ventana_padre = ventana

        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        self.pila = QStackedWidget()
        raiz.addWidget(self.pila, 1)
        self.cartel = _cartel()
        self.pila.addWidget(self.cartel)

        self._crear_vista()
        self._crear_panel()
        self._crear_resumen()
        self._crear_dovelas()

        documento.suscribir(self._refrescar)
        tema.suscribir(self._al_tema)
        self._refrescar()

    def _al_tema(self):
        if self._ultimo is not None:
            self._actualizar_vistas(self._ultimo)

    # ------------------------------------------------------------------ construcción
    def _crear_vista(self):
        """Área central: cartel, círculo crítico y mapa de FS."""
        self.vista = QStackedWidget()
        self.cartel_vista = _cartel()
        self.lienzo_circulo = LienzoCirculoCritico(self.documento, self.mensaje)
        self.lienzo_mapa = LienzoMapaFS(self.documento, self.mensaje)
        for w in (self.cartel_vista, self.lienzo_circulo, self.lienzo_mapa):
            self.vista.addWidget(w)

    def _crear_panel(self):
        area, lay = estilo.columna_izquierda(None)
        lay.setContentsMargins(6, 2, 6, 6)
        lay.setSpacing(6)
        self.contenido = area
        self.pila.addWidget(area)

        self.etiqueta_info = estilo.nota("")
        self.etiqueta_info.setWordWrap(True)
        lay.addWidget(self.etiqueta_info)

        sel = QGridLayout()
        sel.setContentsMargins(0, 0, 0, 0)
        sel.addWidget(QLabel("Condición"), 0, 0)
        self.combo_condicion = QComboBox()
        for clave, texto in CONDICIONES:
            self.combo_condicion.addItem(texto, clave)
        self.combo_condicion.activated.connect(lambda _i: self._cambio_seleccion())
        sel.addWidget(self.combo_condicion, 0, 1, 1, 2)
        sel.addWidget(QLabel("Método"), 1, 0)
        self.combo_metodo = QComboBox()
        self._claves_combo: tuple = ()
        self._poner_metodos_combo(tuple(c for c, _ in METODOS if c in self.documento.proyecto.analisis["metodos"]))
        self.combo_metodo.activated.connect(lambda _i: self._cambio_seleccion())
        sel.addWidget(self.combo_metodo, 1, 1, 1, 2)
        sel.addWidget(QLabel("Vista"), 2, 0)
        grupo = QButtonGroup(self)
        grupo.setExclusive(True)
        self.botones_vista: dict[str, QPushButton] = {}
        for k, (clave, texto) in enumerate(VISTAS):
            b = QPushButton(texto)
            b.setCheckable(True)
            b.setChecked(clave == self.vista_elegida)
            b.clicked.connect(lambda _c=False, v=clave: self.ver(v))
            grupo.addButton(b)
            sel.addWidget(b, 2, 1 + k)
            self.botones_vista[clave] = b
        sel.setColumnStretch(1, 1)
        sel.setColumnStretch(2, 1)
        lay.addLayout(sel)

        self.etiqueta_veredicto = QLabel("")
        self.etiqueta_veredicto.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.etiqueta_veredicto.setWordWrap(True)
        f = QFont("Segoe UI", 13)
        f.setBold(True)
        self.etiqueta_veredicto.setFont(f)
        estilo.poner_caja(self.etiqueta_veredicto, "info")
        lay.addWidget(self.etiqueta_veredicto)
        self.etiqueta_datos = QLabel("")
        self.etiqueta_datos.setTextFormat(Qt.TextFormat.RichText)
        self.etiqueta_datos.setWordWrap(True)
        lay.addWidget(self.etiqueta_datos)

        self.tarjetas = {}
        for clave, nombre in CONDICIONES:
            t = TarjetaCondicion(nombre)
            lay.addWidget(t)
            self.tarjetas[clave] = t

        self.zona_avisos = QVBoxLayout()
        self.zona_avisos.setSpacing(5)
        lay.addLayout(self.zona_avisos)
        self.nota_borde = estilo.nota(SUGERENCIA_BORDE)
        lay.addWidget(self.nota_borde)
        self.boton_ampliar = QPushButton("Ampliar grilla y calcular de nuevo")
        self.boton_ampliar.setProperty("primario", True)
        self.boton_ampliar.setMinimumHeight(30)
        self.boton_ampliar.clicked.connect(self.ampliar_y_calcular)
        lay.addWidget(self.boton_ampliar)

        self.boton_resumen = QPushButton("Resumen completo...")
        self.boton_resumen.clicked.connect(lambda: self.abrir_resumen())
        lay.addWidget(self.boton_resumen)
        self.boton_dovelas = QPushButton("Tabla de dovelas...")
        self.boton_dovelas.clicked.connect(lambda: self.abrir_dovelas())
        lay.addWidget(self.boton_dovelas)
        self.boton_imagen = QPushButton("Guardar imagen...")
        self.boton_imagen.clicked.connect(lambda: self.guardar_imagen())
        lay.addWidget(self.boton_imagen)
        lay.addStretch(1)

    def _crear_resumen(self):
        w = self.ventana_resumen = VentanaResultados("Resumen de resultados", self._ventana_padre, 940, 270)
        self.tabla_resumen = crear_tabla(COLUMNAS_RESUMEN, 150)
        self.tabla_resumen.setMaximumHeight(34 + 4 * 30)
        self.tabla_resumen.setMinimumHeight(34 + 4 * 30)
        self.tabla_resumen.verticalHeader().setDefaultSectionSize(30)
        cab = self.tabla_resumen.horizontalHeader()
        for col, ancho in ((0, 112), (1, 124), (2, 64), (3, 58), (4, 70), (5, 84), (6, 52)):
            cab.setSectionResizeMode(col, QHeaderView.ResizeMode.Fixed)
            self.tabla_resumen.setColumnWidth(col, ancho)
        cab.setSectionResizeMode(7, QHeaderView.ResizeMode.Stretch)
        self.tabla_resumen.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        w.lay.addWidget(self.tabla_resumen)
        self.caja_busqueda = estilo.nota("")
        w.lay.addWidget(self.caja_busqueda)
        w.lay.addStretch(1)

    def _crear_dovelas(self):
        w = self.ventana_dovelas = VentanaResultados("Tabla de dovelas", self._ventana_padre, 1040, 560)
        self.etiqueta_dovelas = QLabel("")
        self.etiqueta_dovelas.setTextFormat(Qt.TextFormat.RichText)
        self.etiqueta_dovelas.setWordWrap(True)
        w.lay.addWidget(self.etiqueta_dovelas)
        self.tabla_dovelas = crear_tabla(tuple(encabezados_dovelas("tonf")), 200)
        self.tabla_dovelas.setMaximumHeight(16777215)
        self.tabla_dovelas.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.tabla_dovelas.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.tabla_dovelas.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabla_dovelas.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        w.lay.addWidget(self.tabla_dovelas, 1)
        # los totales van en una fila fija bajo la tabla (siempre visible); la barra vertical está siempre para que
        # las columnas de las dos tablas coincidan
        self.tabla_totales = crear_tabla(tuple(encabezados_dovelas("tonf")), 34)
        self.tabla_totales.setMaximumHeight(34)
        self.tabla_totales.setMinimumHeight(34)
        self.tabla_totales.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.tabla_totales.horizontalHeader().setVisible(False)
        self.tabla_totales.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabla_totales.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.tabla_totales.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.tabla_totales.setRowCount(1)
        self.tabla_totales.verticalHeader().setDefaultSectionSize(28)
        w.lay.addWidget(self.tabla_totales)

    # ------------------------------------------------------------------ vistas y ventanas
    @property
    def hay_mapa(self) -> bool:
        r = self.documento.resultado
        return r is not None and r.modo == "busqueda"

    def ver(self, vista: str) -> None:
        """Elige lo que muestra el área central: "circulo" o "mapa" (solo en modo búsqueda)."""
        if vista == "mapa" and not self.hay_mapa:
            vista = "circulo"
        self.vista_elegida = vista
        self.botones_vista[vista].setChecked(True)
        if self.documento.resultado is None:
            self.vista.setCurrentWidget(self.cartel_vista)
        else:
            self.vista.setCurrentWidget(self.lienzo_mapa if vista == "mapa" else self.lienzo_circulo)
        if self.al_vista:
            self.al_vista()

    def lienzo_actual(self):
        w = self.vista.currentWidget()
        return None if w is self.cartel_vista else w

    def abrir_resumen(self) -> None:
        if self.documento.resultado is not None:
            self.ventana_resumen.mostrar()

    def abrir_dovelas(self) -> None:
        if self.documento.resultado is not None:
            self.ventana_dovelas.mostrar()

    def ventanas(self) -> tuple:
        return self.ventana_resumen, self.ventana_dovelas

    def guardar_imagen(self) -> None:
        """Guarda en PNG lo que muestra el área central."""
        lienzo = self.lienzo_actual()
        if lienzo is None:
            return
        nombre = "mapa_fs.png" if lienzo is self.lienzo_mapa else "circulo_critico.png"
        self._guardar_imagen(lienzo, nombre)

    # ------------------------------------------------------------------ selección
    @property
    def condicion(self) -> str:
        return self.combo_condicion.currentData()

    @property
    def metodo(self) -> str:
        return self.combo_metodo.currentData()

    def _cambio_seleccion(self):
        if self._ultimo is not None:
            self._actualizar_vistas(self._ultimo)

    # ------------------------------------------------------------------ refresco
    def _refrescar(self):
        r = self.documento.resultado
        if r is None:
            self._ultimo = None
            texto = TEXTO_DESACTUALIZADO if self.documento.resultado_desactualizado else TEXTO_SIN_RESULTADOS
            self.cartel.setText(texto)
            self.cartel_vista.setText(texto)
            self.pila.setCurrentWidget(self.cartel)
            self.vista.setCurrentWidget(self.cartel_vista)
            self.etiqueta_info.setText("")
            for w in self.ventanas():                       # no dejar a la vista cifras que ya no valen
                w.hide()
            return
        sistema = self.documento.proyecto.unidades
        nuevo = r is not self._ultimo or sistema != self._unidades        # otro resultado u otro sistema de unidades
        self._ultimo = r
        self._unidades = sistema
        self.pila.setCurrentWidget(self.contenido)
        self.botones_vista["mapa"].setVisible(r.modo == "busqueda")
        self.ver(self.vista_elegida)
        if nuevo:
            self._actualizar_vistas(r)

    def _poner_metodos_combo(self, claves: tuple) -> None:
        """El selector de método lleva solo los métodos calculados; conserva la elección si sigue disponible."""
        if tuple(claves) == self._claves_combo:
            return
        actual = self.combo_metodo.currentData()
        self.combo_metodo.blockSignals(True)
        self.combo_metodo.clear()
        for clave in claves:
            self.combo_metodo.addItem(NOMBRE_METODO[clave], clave)
        i = self.combo_metodo.findData(actual)
        self.combo_metodo.setCurrentIndex(i if i >= 0 else 0)
        self.combo_metodo.blockSignals(False)
        self._claves_combo = tuple(claves)

    def _actualizar_vistas(self, r):
        self._poner_metodos_combo(tuple(c for c, _ in r.nombres_metodos))
        self.etiqueta_info.setText(f"{r.norma} - {'Permanente' if r.condicion == 'permanente' else 'Temporal'} - "
                                   f"k<sub>h</sub> = {kh_texto(r.coeficiente.kh)}")
        self._llenar_resumen(r)
        self._llenar_circulo(r)
        self._llenar_dovelas(r)
        self._llenar_mapa(r)

    # ------------------------------------------------------------------ resumen
    def _llenar_resumen(self, r):
        modo = "Búsqueda del círculo crítico" if r.modo == "busqueda" else "Círculo definido"
        variante = "Hvorslev" if r.variante == "hvorslev" else "clásica"
        metodos = ", ".join(n for _c, n in r.nombres_metodos)
        fellenius = f", Fellenius {variante}" if "fellenius" in r.metodos else ""
        self.etiqueta_datos.setText(
            f"<b>{r.norma}</b> - condición {'permanente' if r.condicion == 'permanente' else 'temporal'}. "
            f"{modo}, {r.n_dovelas} dovelas{fellenius}. Métodos: {metodos}. "
            f"k<sub>h</sub> (pseudo-estática) = <b>{kh_texto(r.pseudoestatico.kh)}</b>, "
            f"k<sub>v</sub> = {num(r.pseudoestatico.kv, 3)}.")
        ok, fallas = memoria.veredicto(r)
        if ok:
            self.etiqueta_veredicto.setText("Veredicto: CUMPLE")
        else:
            n = len(fallas)
            self.etiqueta_veredicto.setText(f"Veredicto: NO CUMPLE: {n} {'observación' if n == 1 else 'observaciones'}")
        self.etiqueta_veredicto.setToolTip("\n".join(fallas))
        estilo.poner_caja(self.etiqueta_veredicto, "cumple" if ok else "nocumple")
        t = self.tabla_resumen
        t_ui = tema.actual()
        n_filas = 2 * len(r.metodos)
        t.setRowCount(n_filas)
        t.setMinimumHeight(34 + n_filas * 30)
        t.setMaximumHeight(34 + n_filas * 30)
        if self.ventana_resumen.height() < 150 + n_filas * 30:
            self.ventana_resumen.resize(self.ventana_resumen.width(), 150 + n_filas * 30)
        fila = 0
        for cond_clave, cond_nombre in CONDICIONES:
            cond = r.condicion_de(cond_clave)
            tarjeta = {}
            estados = []
            for met_clave, met_nombre in cond.nombres_metodos:
                v = cond.verificacion(met_clave)
                crit = cond.critico(met_clave)
                fg, bg = estado_color(v.estado, t_ui)
                estados.append(v.estado)
                tarjeta[met_clave] = (met_nombre, fs_texto(v.fs), num(v.minimo, 2), margen_texto(v.margen), v.estado)
                celdas = (cond_nombre, met_nombre, fs_texto(v.fs), num(v.minimo, 2), margen_texto(v.margen),
                          estado_texto(v.estado), kh_texto(cond.kh), self._texto_circulo(crit))
                for col, texto in enumerate(celdas):
                    poner_celda(t, fila, col, texto, False)
                    it = t.item(fila, col)
                    it.setBackground(QBrush(QColor(bg)) if col == 5 else QBrush())
                    it.setForeground(QBrush(QColor(fg if col == 5 else t_ui.texto)))
                    al = Qt.AlignmentFlag.AlignLeft if col in (0, 1, 7) else Qt.AlignmentFlag.AlignCenter
                    it.setTextAlignment(al | Qt.AlignmentFlag.AlignVCenter)
                    f = it.font()
                    f.setBold(col in (2, 5))
                    it.setFont(f)
                    if col == 2:
                        it.setToolTip(fs_texto(v.fs))
                fila += 1
            self.tarjetas[cond_clave].poner(estado_global(estados), tarjeta, cond.kh)
        self._llenar_avisos(r)
        partes = []
        for cond_clave, cond_nombre in CONDICIONES:
            b = r.condicion_de(cond_clave).busqueda
            if b is not None:
                partes.append(f"{cond_nombre}: {b.evaluados} círculos evaluados, {b.validos} válidos")
        self.caja_busqueda.setText(" - ".join(partes))
        self.caja_busqueda.setVisible(bool(partes))

    def _llenar_avisos(self, r):
        """Avisos sin repetir: informativos en gris con una "i", los que piden atención en ámbar (nunca en rojo)."""
        while self.zona_avisos.count():
            w = self.zona_avisos.takeAt(0).widget()
            if w is not None:
                w.deleteLater()
        lista = _avisos.avisos_mostrados(r)
        for a in lista:
            fila = QWidget()
            hl = QHBoxLayout(fila)
            hl.setContentsMargins(0, 0, 0, 0)
            hl.setSpacing(6)
            if a.nivel == "info":
                i = QLabel("i")
                i.setProperty("insignia", "true")
                i.setAlignment(Qt.AlignmentFlag.AlignCenter)
                i.setFixedSize(20, 20)
                hl.addWidget(i, 0, Qt.AlignmentFlag.AlignTop)
            e = QLabel(a.linea)
            e.setWordWrap(True)
            estilo.poner_caja(e, "info" if a.nivel == "info" else "aviso")
            hl.addWidget(e, 1)
            self.zona_avisos.addWidget(fila)
        borde = any(a.ampliable for a in lista)
        self.nota_borde.setVisible(borde)
        self.boton_ampliar.setVisible(borde and _avisos.ampliacion(r, self.documento.proyecto) is not None)

    def ampliar_y_calcular(self):
        """Amplía un 30 % la grilla y las tangencias hacia el lado alcanzado y vuelve a calcular (Análisis)."""
        r = self.documento.resultado
        if r is None:
            return
        a = _avisos.ampliacion(r, self.documento.proyecto)
        if a is None:
            return
        try:
            self.documento.editar("Ampliar grilla", lambda p: p.poner_analisis(grilla=a["grilla"],
                                                                                tangencias=a["tangencias"]))
        except ValueError as e:
            self.mensaje(str(e))
            return
        if self.al_ampliar:
            self.al_ampliar()

    @staticmethod
    def _texto_circulo(a) -> str:
        if a is None:
            return "-"
        c = a.circulo
        return f"centro ({num(c.xc, 2)}; {num(c.yc, 2)}), R = {num(c.R, 2)} m"

    # ------------------------------------------------------------------ círculo crítico
    def _llenar_circulo(self, r):
        cond = r.condicion_de(self.condicion)
        v = cond.verificacion(self.metodo)
        crit = cond.critico(self.metodo)
        texto = (f"{NOMBRE_METODO[self.metodo]} - {NOMBRE_CONDICION[self.condicion]}\n"
                 f"FS = {fs_texto(v.fs)}   (mínimo {num(v.minimo, 2)})   {estado_texto(v.estado)}")
        if crit is not None:
            c = crit.circulo
            texto += f"\ncentro ({num(c.xc, 2)}; {num(c.yc, 2)})   R = {num(c.R, 2)} m"
        else:
            texto += "\nsin círculo crítico"
        self.lienzo_circulo.mostrar(crit, texto, v.estado)

    def _guardar_imagen(self, lienzo, nombre: str):
        ruta = self._pedir_guardar(self._ventana_padre, "Guardar imagen", "Imagen PNG (*.png)", nombre)
        if not ruta:
            return
        if not ruta.lower().endswith(".png"):
            ruta += ".png"
        try:
            lienzo.exportar_png(ruta)
        except OSError as e:
            mensajes.showerror("No se pudo guardar", str(e), parent=self._ventana_padre)
            return
        self.mensaje(f"Imagen guardada: {ruta}")

    # ------------------------------------------------------------------ dovelas
    def _llenar_dovelas(self, r):
        cond = r.condicion_de(self.condicion)
        crit = cond.critico(self.metodo)
        res = None if crit is None else crit.resultado(self.metodo)
        t = self.tabla_dovelas
        encabezados = encabezados_dovelas(self.documento.proyecto.unidades, self.metodo)
        for tabla in (t, self.tabla_totales):
            if tabla.columnCount() != len(encabezados):
                tabla.setColumnCount(len(encabezados))
            tabla.setHorizontalHeaderLabels(encabezados)
        ancho = 1040 + 70 * (len(encabezados) - len(COLUMNAS_DOVELAS))
        if self.ventana_dovelas.width() < ancho:
            self.ventana_dovelas.resize(ancho, self.ventana_dovelas.height())
        if crit is None or res is None or not crit.discretizacion.valida:
            t.setRowCount(0)
            for col in range(self.tabla_totales.columnCount()):
                it = self.tabla_totales.item(0, col)
                if it is not None:
                    it.setText("")
            self.etiqueta_dovelas.setText("No hay dovelas: el método no dio solución para este círculo.")
            return
        dovelas = crit.discretizacion.dovelas
        t.setRowCount(len(dovelas))
        sis = self.documento.proyecto.unidades
        f = lambda v, mag: num_u(v, mag, sis)  # noqa: E731
        for i, (dv, fila) in enumerate(zip(dovelas, res.filas)):
            valores = (str(fila.numero), num(dv.b, 3), num(dv.alfa, 2), num(dv.largo_base, 3), f(dv.W, "fuerza"),
                       f(dv.Q, "fuerza"), f(dv.c, "presion"), num(dv.phi, 2), f(dv.u, "presion"),
                       f(fila.actuante, "fuerza"), f(fila.sismo, "fuerza"), f(fila.resistente, "fuerza"),
                       num(fila.m_alfa, 3) if fila.m_alfa is not None else "-")
            valores += tuple(f(v, "fuerza") if v is not None else "-"
                             for v in (fila.normal, fila.E, fila.X)[:len(COLUMNAS_EXTRA.get(self.metodo, ()))])
            for col, texto in enumerate(valores):
                poner_celda(t, i, col, texto, False)
                t.item(i, col).setBackground(QBrush())
        suma = lambda vals: num(sum(vals), 3)  # noqa: E731
        sumau = lambda vals: f(sum(vals), "fuerza")  # noqa: E731
        totales = ("Σ", suma(d.b for d in dovelas), "", suma(d.largo_base for d in dovelas), sumau(d.W for d in dovelas),
                   sumau(d.Q for d in dovelas), "", "", "", sumau(x.actuante for x in res.filas),
                   sumau(x.sismo for x in res.filas), sumau(x.resistente for x in res.filas), "")
        totales += ("",) * len(COLUMNAS_EXTRA.get(self.metodo, ()))
        if self.metodo == "janbu":
            totales = totales[:-1] + (sumau(x.normal for x in res.filas),)
        fg, bg = tema.actual().info[:2]
        tt = self.tabla_totales
        for col, texto in enumerate(totales):
            poner_celda(tt, 0, col, texto, False)
            it = tt.item(0, col)
            it.setBackground(QBrush(QColor(bg)))
            it.setForeground(QBrush(QColor(fg)))
            fuente = it.font()
            fuente.setBold(True)
            it.setFont(fuente)
            it.setTextAlignment(Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignVCenter)
        v = cond.verificacion(self.metodo)
        self.etiqueta_dovelas.setText(
            f"<b>{NOMBRE_METODO[self.metodo]} - {NOMBRE_CONDICION[self.condicion].lower()}</b>: "
            f"Σ resistente = {f(res.suma_resistente, 'fuerza')} {unidades.etiqueta('fuerza', sis)}, "
            f"Σ actuante (con sismo) = {f(res.suma_actuante, 'fuerza')} {unidades.etiqueta('fuerza', sis)}, "
            f"FS = <b>{fs_texto(v.fs)}</b>. {self._nota_metodo(res)}")

    @staticmethod
    def _nota_metodo(res) -> str:
        """Texto bajo la tabla de dovelas: qué representan los términos y los datos propios del método."""
        if res.f0 is not None:
            return (f"Los términos son fuerzas horizontales (resistente = S·cos α, actuante = N·sin α). Janbu "
                    f"simplificado: FS = {num(res.fs_sin_corregir, 3)}; factor de corrección f<sub>0</sub> = "
                    f"<b>{num(res.f0, 3)}</b>; FS corregido = f<sub>0</sub> x FS simplificado. N en la base.")
        if res.lam is not None:
            return (f"Los términos son momentos divididos por el radio. λ = <b>{num(res.lam, 3)}</b>; N en la base y "
                    "fuerzas E y X entre dovelas (E positiva en compresión, en la cara del pie de cada dovela).")
        return "Los términos son momentos divididos por el radio."

    # ------------------------------------------------------------------ mapa de FS
    def _llenar_mapa(self, r):
        cond = r.condicion_de(self.condicion)
        if cond.busqueda is None:
            self.lienzo_mapa.mostrar((), self.metodo, "")
            return
        self.lienzo_mapa.mostrar(cond.busqueda.mapa, self.metodo,
                                 f"Mapa de FS - {NOMBRE_METODO[self.metodo]} - {NOMBRE_CONDICION[self.condicion]}")
