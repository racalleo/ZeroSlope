"""Pestaña Resultados: resumen con la verificación normativa, círculo crítico, tabla de dovelas y mapa de FS."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QFont
from PySide6.QtWidgets import (QComboBox, QFrame, QHBoxLayout, QHeaderView, QLabel, QPushButton, QScrollArea,
                               QSplitter, QStackedWidget, QTabWidget, QTableWidget, QVBoxLayout, QWidget)

from .. import avisos as _avisos, memoria, unidades
from ..calculo import CONDICIONES, METODOS
from ..formato import estado_color, estado_global, estado_texto, fs_texto, kh_texto, margen_texto, num, num_u
from . import estilo, tema
from .lienzo_resultados import LienzoCirculoCritico, LienzoMapaFS
from .qtk import mensajes
from .tablas import crear_tabla, poner_celda

TEXTO_DESACTUALIZADO = "Resultados desactualizados: calcule de nuevo en la pestaña Análisis"
TEXTO_SIN_RESULTADOS = "Aún no hay resultados: calcule en la pestaña Análisis"
SUGERENCIA_BORDE = "Conviene ampliar la grilla de centros o el rango de tangencias y volver a buscar."
VEREDICTO = {"cumple": "CUMPLE", "no cumple": "NO CUMPLE", "inestable": "INESTABLE", "sin resultado": "SIN RESULTADO"}
CAJA_ESTADO = {"cumple": "cumple", "no cumple": "nocumple", "inestable": "nocumple", "sin resultado": "info"}
COLUMNAS_RESUMEN = ("Condición", "Método", "FS", "Mínimo", "Margen", "Estado", "k<sub>h</sub>", "Círculo crítico")
# encabezados con {fuerza} y {presion} según el sistema de unidades, y la magnitud de cada columna (None = sin unidad
# que convertir)
COLUMNAS_DOVELAS = ("n", "b (m)", "α (°)", "Δl (m)", "W ({fuerza})", "Q ({fuerza})", "c' ({presion})", "φ' (°)",
                    "u ({presion})", "Actuante", "Sismo", "Resistente", "m_α")
MAGNITUD_DOVELAS = (None, None, None, None, "fuerza", "fuerza", "presion", None, "presion", "fuerza", "fuerza",
                    "fuerza", None)


def encabezados_dovelas(sistema: str) -> list[str]:
    et = unidades.etiquetas(sistema)
    return [t.format_map(et) for t in COLUMNAS_DOVELAS]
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
        for clave, _nombre in METODOS:
            e = QLabel("")
            e.setTextFormat(Qt.TextFormat.RichText)
            e.setWordWrap(True)
            lay.addWidget(e)
            self.lineas[clave] = e

    def poner(self, estado: str, filas: dict, kh: float | None):
        """`filas`: {método: (nombre, fs, mínimo, margen, estado)}."""
        self.etiqueta_estado.setText(VEREDICTO[estado])
        estilo.poner_caja(self.etiqueta_estado, CAJA_ESTADO[estado])
        self.etiqueta_kh.setText(f"k<sub>h</sub> = <b>{kh_texto(kh)}</b>")
        for clave, (nombre, fs, minimo, margen, est) in filas.items():
            self.lineas[clave].setText(f"<b>{nombre}</b>: FS = <b>{fs}</b> (mínimo {minimo}, margen {margen}) - "
                                       f"{estado_texto(est).lower()}")


class PestanaResultados(QWidget):
    def __init__(self, documento, mensaje):
        super().__init__()
        self.documento = documento
        self.mensaje = mensaje
        self._pedir_guardar = mensajes.guardar                 # se puede sustituir en las pruebas
        self._ultimo = None                                    # resultado que muestran las vistas
        self._unidades = "tonf"                                # sistema de unidades con que se llenaron las vistas
        self.al_ampliar = None                                 # () tras ampliar la grilla: lanza el cálculo

        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(8, 6, 8, 6)
        barra = QHBoxLayout()
        barra.addWidget(QLabel("Condición"))
        self.combo_condicion = QComboBox()
        for clave, texto in CONDICIONES:
            self.combo_condicion.addItem(texto, clave)
        self.combo_condicion.activated.connect(lambda _i: self._cambio_seleccion())
        barra.addWidget(self.combo_condicion)
        barra.addSpacing(12)
        barra.addWidget(QLabel("Método"))
        self.combo_metodo = QComboBox()
        for clave, texto in METODOS:
            self.combo_metodo.addItem(texto, clave)
        self.combo_metodo.activated.connect(lambda _i: self._cambio_seleccion())
        barra.addWidget(self.combo_metodo)
        barra.addStretch(1)
        self.etiqueta_info = estilo.nota("")
        self.etiqueta_info.setWordWrap(False)
        barra.addWidget(self.etiqueta_info)
        raiz.addLayout(barra)

        self.pila = QStackedWidget()
        raiz.addWidget(self.pila, 1)
        self.cartel = QLabel(TEXTO_SIN_RESULTADOS)
        self.cartel.setAlignment(Qt.AlignmentFlag.AlignCenter)
        f = QFont("Segoe UI", 14)
        self.cartel.setFont(f)
        self.cartel.setProperty("nota", "true")
        self.pila.addWidget(self.cartel)

        self.subpestanas = QTabWidget()
        self.pila.addWidget(self.subpestanas)
        self._crear_resumen()
        self._crear_circulo()
        self._crear_dovelas()
        self._crear_mapa()

        documento.suscribir(self._refrescar)
        tema.suscribir(self._al_tema)
        self._refrescar()

    def _al_tema(self):
        if self._ultimo is not None:
            self._actualizar_vistas(self._ultimo)

    # ------------------------------------------------------------------ construcción de las subpestañas
    def _crear_resumen(self):
        w = QWidget()
        raiz = QHBoxLayout(w)
        raiz.setContentsMargins(0, 0, 0, 0)
        divisor = QSplitter(Qt.Orientation.Horizontal)
        divisor.setChildrenCollapsible(False)
        raiz.addWidget(divisor)

        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        cont = QWidget()
        cont.setObjectName("columna")
        cont.setStyleSheet("QWidget#columna { background: transparent; }")
        lay = QVBoxLayout(cont)
        lay.setContentsMargins(6, 8, 10, 6)
        lay.setSpacing(8)
        area.setWidget(cont)
        divisor.addWidget(area)

        self.etiqueta_veredicto = QLabel("")
        self.etiqueta_veredicto.setAlignment(Qt.AlignmentFlag.AlignCenter)
        f = QFont("Segoe UI", 15)
        f.setBold(True)
        self.etiqueta_veredicto.setFont(f)
        estilo.poner_caja(self.etiqueta_veredicto, "info")
        lay.addWidget(self.etiqueta_veredicto)
        self.etiqueta_datos = QLabel("")
        self.etiqueta_datos.setTextFormat(Qt.TextFormat.RichText)
        self.etiqueta_datos.setWordWrap(True)
        lay.addWidget(self.etiqueta_datos)

        fila = QHBoxLayout()
        fila.setSpacing(8)
        self.tarjetas = {}
        for clave, nombre in CONDICIONES:
            t = TarjetaCondicion(nombre)
            fila.addWidget(t, 1)
            self.tarjetas[clave] = t
        lay.addLayout(fila)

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
        lay.addWidget(self.tabla_resumen)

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
        self.caja_busqueda = estilo.nota("")
        lay.addWidget(self.caja_busqueda)
        lay.addStretch(1)

        self.lienzo_resumen = LienzoCirculoCritico(self.documento, self.mensaje)
        divisor.addWidget(estilo.tarjeta(self.lienzo_resumen))
        estilo.repartir(divisor, 640, 560)
        self.subpestanas.addTab(w, "Resumen")

    def _crear_circulo(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(6, 6, 6, 6)
        self.lienzo_circulo = LienzoCirculoCritico(self.documento, self.mensaje)
        lay.addWidget(estilo.tarjeta(self.lienzo_circulo), 1)
        fila = QHBoxLayout()
        self.boton_imagen_circulo = QPushButton("Guardar imagen")
        self.boton_imagen_circulo.clicked.connect(lambda: self._guardar_imagen(self.lienzo_circulo,
                                                                              "circulo_critico.png"))
        fila.addWidget(self.boton_imagen_circulo)
        fila.addStretch(1)
        lay.addLayout(fila)
        self.subpestanas.addTab(w, "Círculo crítico")

    def _crear_dovelas(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(6, 6, 6, 6)
        self.etiqueta_dovelas = QLabel("")
        self.etiqueta_dovelas.setTextFormat(Qt.TextFormat.RichText)
        self.etiqueta_dovelas.setWordWrap(True)
        lay.addWidget(self.etiqueta_dovelas)
        self.tabla_dovelas = crear_tabla(tuple(encabezados_dovelas("tonf")), 200)
        self.tabla_dovelas.setMaximumHeight(16777215)
        self.tabla_dovelas.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.tabla_dovelas.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.tabla_dovelas.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabla_dovelas.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        lay.addWidget(self.tabla_dovelas, 1)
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
        lay.addWidget(self.tabla_totales)
        self.subpestanas.addTab(w, "Dovelas")

    def _crear_mapa(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(6, 6, 6, 6)
        self.lienzo_mapa = LienzoMapaFS(self.documento, self.mensaje)
        lay.addWidget(estilo.tarjeta(self.lienzo_mapa), 1)
        fila = QHBoxLayout()
        self.boton_imagen_mapa = QPushButton("Guardar imagen")
        self.boton_imagen_mapa.clicked.connect(lambda: self._guardar_imagen(self.lienzo_mapa, "mapa_fs.png"))
        fila.addWidget(self.boton_imagen_mapa)
        n = estilo.nota("Cada punto es un centro de la grilla; el color es el menor FS entre sus radios.")
        n.setWordWrap(False)
        fila.addWidget(n)
        fila.addStretch(1)
        lay.addLayout(fila)
        self.indice_mapa = self.subpestanas.addTab(w, "Mapa de FS")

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
            self.cartel.setText(TEXTO_DESACTUALIZADO if self.documento.resultado_desactualizado
                                else TEXTO_SIN_RESULTADOS)
            self.pila.setCurrentWidget(self.cartel)
            self.etiqueta_info.setText("")
            return
        sistema = self.documento.proyecto.unidades
        nuevo = r is not self._ultimo or sistema != self._unidades        # otro resultado u otro sistema de unidades
        self._ultimo = r
        self._unidades = sistema
        self.pila.setCurrentWidget(self.subpestanas)
        self.subpestanas.setTabVisible(self.indice_mapa, r.modo == "busqueda")
        if nuevo:
            self._actualizar_vistas(r)

    def _actualizar_vistas(self, r):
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
        self.etiqueta_datos.setText(
            f"<b>{r.norma}</b> - condición {'permanente' if r.condicion == 'permanente' else 'temporal'}. "
            f"{modo}, {r.n_dovelas} dovelas, Fellenius {variante}. "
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
        t.setRowCount(4)
        fila = 0
        for cond_clave, cond_nombre in CONDICIONES:
            cond = r.condicion_de(cond_clave)
            tarjeta = {}
            estados = []
            for met_clave, met_nombre in METODOS:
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
        self.lienzo_resumen.mostrar(crit, texto, v.estado)

    def _guardar_imagen(self, lienzo, nombre: str):
        ruta = self._pedir_guardar(self, "Guardar imagen", "Imagen PNG (*.png)", nombre)
        if not ruta:
            return
        if not ruta.lower().endswith(".png"):
            ruta += ".png"
        try:
            lienzo.exportar_png(ruta)
        except OSError as e:
            mensajes.showerror("No se pudo guardar", str(e), parent=self)
            return
        self.mensaje(f"Imagen guardada: {ruta}")

    # ------------------------------------------------------------------ dovelas
    def _llenar_dovelas(self, r):
        cond = r.condicion_de(self.condicion)
        crit = cond.critico(self.metodo)
        res = None if crit is None else (crit.bishop if self.metodo == "bishop" else crit.fellenius)
        t = self.tabla_dovelas
        for tabla in (t, self.tabla_totales):
            tabla.setHorizontalHeaderLabels(encabezados_dovelas(self.documento.proyecto.unidades))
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
            for col, texto in enumerate(valores):
                poner_celda(t, i, col, texto, False)
                t.item(i, col).setBackground(QBrush())
        suma = lambda vals: num(sum(vals), 3)  # noqa: E731
        sumau = lambda vals: f(sum(vals), "fuerza")  # noqa: E731
        totales = ("Σ", suma(d.b for d in dovelas), "", suma(d.largo_base for d in dovelas), sumau(d.W for d in dovelas),
                   sumau(d.Q for d in dovelas), "", "", "", sumau(x.actuante for x in res.filas),
                   sumau(x.sismo for x in res.filas), sumau(x.resistente for x in res.filas), "")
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
            f"FS = <b>{fs_texto(v.fs)}</b>. "
            "Los términos son momentos divididos por el radio.")

    # ------------------------------------------------------------------ mapa de FS
    def _llenar_mapa(self, r):
        cond = r.condicion_de(self.condicion)
        if cond.busqueda is None:
            self.lienzo_mapa.mostrar((), self.metodo, "")
            return
        self.lienzo_mapa.mostrar(cond.busqueda.mapa, self.metodo,
                                 f"Mapa de FS - {NOMBRE_METODO[self.metodo]} - {NOMBRE_CONDICION[self.condicion]}")
