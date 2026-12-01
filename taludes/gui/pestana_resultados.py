"""Pestaña Resultados: resumen con la verificación normativa, círculo crítico, tabla de dovelas y mapa de FS."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QFont
from PySide6.QtWidgets import (QComboBox, QHBoxLayout, QHeaderView, QLabel, QPushButton, QStackedWidget, QTabWidget,
                               QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from ..calculo import CONDICIONES, METODOS
from ..formato import estado_color, estado_texto, fs_texto, kh_texto, margen_texto, num
from . import estilo
from .lienzo_resultados import LienzoCirculoCritico, LienzoMapaFS
from .qtk import COLOR_FILA, mensajes
from .tablas import crear_tabla, poner_celda

TEXTO_DESACTUALIZADO = "Resultados desactualizados: calcule de nuevo en la pestaña Análisis"
TEXTO_SIN_RESULTADOS = "Aún no hay resultados: calcule en la pestaña Análisis"
SUGERENCIA_BORDE = "Amplíe la grilla de centros o el rango de tangencias en la pestaña Análisis y calcule de nuevo."
COLUMNAS_RESUMEN = ("Condición", "Método", "FS", "Mínimo", "Margen", "Estado", "kh", "Círculo crítico")
COLUMNAS_DOVELAS = ("n", "b (m)", "α (°)", "Δl (m)", "W (tonf/m)", "Q (tonf/m)", "c' (tonf/m²)", "φ' (°)",
                    "u (tonf/m²)", "Actuante", "Sismo", "Resistente", "m_α")
NOMBRE_CONDICION = dict(CONDICIONES)
NOMBRE_METODO = dict(METODOS)


def _caja(texto: str, fg: str, bg: str, borde: str) -> QLabel:
    e = QLabel(texto)
    e.setWordWrap(True)
    e.setTextFormat(Qt.TextFormat.RichText)
    e.setStyleSheet(f"background:{bg}; color:{fg}; border:1px solid {borde}; border-radius:6px; padding:6px 8px;")
    return e


class PestanaResultados(QWidget):
    def __init__(self, documento, mensaje):
        super().__init__()
        self.documento = documento
        self.mensaje = mensaje
        self._pedir_guardar = mensajes.guardar                 # se puede sustituir en las pruebas
        self._ultimo = None                                    # resultado que muestran las vistas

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
        self.cartel.setStyleSheet("color:#6b6b6b;")
        self.pila.addWidget(self.cartel)

        self.subpestanas = QTabWidget()
        self.pila.addWidget(self.subpestanas)
        self._crear_resumen()
        self._crear_circulo()
        self._crear_dovelas()
        self._crear_mapa()

        documento.suscribir(self._refrescar)
        self._refrescar()

    # ------------------------------------------------------------------ construcción de las subpestañas
    def _crear_resumen(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(6, 8, 6, 6)
        self.etiqueta_datos = QLabel("")
        self.etiqueta_datos.setTextFormat(Qt.TextFormat.RichText)
        self.etiqueta_datos.setWordWrap(True)
        lay.addWidget(self.etiqueta_datos)
        self.tabla_resumen = crear_tabla(COLUMNAS_RESUMEN, 150)
        self.tabla_resumen.setMaximumHeight(16777215)
        self.tabla_resumen.setMaximumHeight(34 + 4 * 30)
        self.tabla_resumen.setMinimumHeight(34 + 4 * 30)
        self.tabla_resumen.verticalHeader().setDefaultSectionSize(30)
        cab = self.tabla_resumen.horizontalHeader()
        for col, ancho in ((0, 110), (1, 130), (2, 190), (3, 66), (4, 72), (5, 100), (6, 66)):
            cab.setSectionResizeMode(col, QHeaderView.ResizeMode.Fixed)
            self.tabla_resumen.setColumnWidth(col, ancho)
        cab.setSectionResizeMode(7, QHeaderView.ResizeMode.Stretch)
        self.tabla_resumen.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        lay.addWidget(self.tabla_resumen)
        self.caja_borde = _caja("", *COLOR_FILA["nocumple"], "#e6a9a1")
        self.caja_avisos = _caja("", *COLOR_FILA["aviso"], "#ecd9a8")
        self.caja_busqueda = estilo.nota("")
        lay.addWidget(self.caja_borde)
        lay.addWidget(self.caja_avisos)
        lay.addWidget(self.caja_busqueda)
        lay.addStretch(1)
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
        n = estilo.nota("Rueda del mouse: zoom. Botón central: desplazar.")
        n.setWordWrap(False)
        fila.addWidget(n)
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
        self.tabla_dovelas = crear_tabla(COLUMNAS_DOVELAS, 200)
        self.tabla_dovelas.setMaximumHeight(16777215)
        self.tabla_dovelas.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.tabla_dovelas.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.tabla_dovelas.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        lay.addWidget(self.tabla_dovelas, 1)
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
        nuevo = r is not self._ultimo
        self._ultimo = r
        self.pila.setCurrentWidget(self.subpestanas)
        self.subpestanas.setTabVisible(self.indice_mapa, r.modo == "busqueda")
        if nuevo:
            self._actualizar_vistas(r)

    def _actualizar_vistas(self, r):
        self.etiqueta_info.setText(f"{r.norma} - {'Permanente' if r.condicion == 'permanente' else 'Temporal'} - "
                                   f"kh = {kh_texto(r.coeficiente.kh)}")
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
            f"kh (pseudo-estática) = <b>{kh_texto(r.pseudoestatico.kh)}</b>, kv = {num(r.pseudoestatico.kv, 3)}.")
        t = self.tabla_resumen
        t.setRowCount(4)
        fila = 0
        for cond_clave, cond_nombre in CONDICIONES:
            cond = r.condicion_de(cond_clave)
            for met_clave, met_nombre in METODOS:
                v = cond.verificacion(met_clave)
                crit = cond.critico(met_clave)
                fg, bg = estado_color(v.estado)
                celdas = (cond_nombre, met_nombre, fs_texto(v.fs), num(v.minimo, 2), margen_texto(v.margen),
                          estado_texto(v.estado), kh_texto(cond.kh), self._texto_circulo(crit))
                for col, texto in enumerate(celdas):
                    poner_celda(t, fila, col, texto, False)
                    it = t.item(fila, col)
                    it.setBackground(QBrush(QColor(bg)) if col == 5 else QBrush())
                    it.setForeground(QBrush(QColor(fg if col == 5 else "#1d1d1f")))
                    al = Qt.AlignmentFlag.AlignLeft if col in (0, 1, 7) else Qt.AlignmentFlag.AlignCenter
                    it.setTextAlignment(al | Qt.AlignmentFlag.AlignVCenter)
                    f = it.font()
                    f.setBold(col in (2, 5))
                    it.setFont(f)
                fila += 1
        bordes, otros = [], []
        for texto in r.avisos:
            (bordes if "borde de la grilla" in texto else otros).append(texto)
        self.caja_borde.setVisible(bool(bordes))
        if bordes:
            self.caja_borde.setText("<b>Atención: el círculo crítico quedó en el borde de la grilla.</b><br>"
                                    + "<br>".join(bordes) + f"<br>{SUGERENCIA_BORDE}")
        self.caja_avisos.setVisible(bool(otros))
        if otros:
            self.caja_avisos.setText("<b>Avisos del cálculo</b><br>" + "<br>".join(otros))
        partes = []
        for cond_clave, cond_nombre in CONDICIONES:
            b = r.condicion_de(cond_clave).busqueda
            if b is not None:
                partes.append(f"{cond_nombre}: {b.evaluados} círculos evaluados, {b.validos} válidos")
        self.caja_busqueda.setText(" - ".join(partes))
        self.caja_busqueda.setVisible(bool(partes))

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
        if crit is None or res is None or not crit.discretizacion.valida:
            t.setRowCount(0)
            self.etiqueta_dovelas.setText("No hay dovelas: el método no dio solución para este círculo.")
            return
        dovelas = crit.discretizacion.dovelas
        t.setRowCount(len(dovelas) + 1)
        for i, (dv, fila) in enumerate(zip(dovelas, res.filas)):
            valores = (str(fila.numero), num(dv.b, 3), num(dv.alfa, 2), num(dv.largo_base, 3), num(dv.W, 3),
                       num(dv.Q, 3), num(dv.c, 3), num(dv.phi, 2), num(dv.u, 3), num(fila.actuante, 3),
                       num(fila.sismo, 3), num(fila.resistente, 3),
                       num(fila.m_alfa, 3) if fila.m_alfa is not None else "-")
            for col, texto in enumerate(valores):
                poner_celda(t, i, col, texto, False)
                t.item(i, col).setBackground(QBrush())
        n = len(dovelas)
        suma = lambda vals: num(sum(vals), 3)  # noqa: E731
        totales = ("Σ", suma(d.b for d in dovelas), "", suma(d.largo_base for d in dovelas), suma(d.W for d in dovelas),
                   suma(d.Q for d in dovelas), "", "", "", suma(f.actuante for f in res.filas),
                   suma(f.sismo for f in res.filas), suma(f.resistente for f in res.filas), "")
        fg, bg = COLOR_FILA["total"]
        for col, texto in enumerate(totales):
            poner_celda(t, n, col, texto, False)
            it = t.item(n, col)
            it.setBackground(QBrush(QColor(bg)))
            it.setForeground(QBrush(QColor(fg)))
            f = it.font()
            f.setBold(True)
            it.setFont(f)
        v = cond.verificacion(self.metodo)
        self.etiqueta_dovelas.setText(
            f"<b>{NOMBRE_METODO[self.metodo]} - {NOMBRE_CONDICION[self.condicion].lower()}</b>: "
            f"Σ resistente = {num(res.suma_resistente, 3)} tonf/m, Σ actuante (con sismo) = "
            f"{num(res.suma_actuante, 3)} tonf/m, FS = <b>{fs_texto(v.fs)}</b>. "
            "Los términos son momentos divididos por el radio.")

    # ------------------------------------------------------------------ mapa de FS
    def _llenar_mapa(self, r):
        cond = r.condicion_de(self.condicion)
        if cond.busqueda is None:
            self.lienzo_mapa.mostrar((), self.metodo, "")
            return
        self.lienzo_mapa.mostrar(cond.busqueda.mapa, self.metodo,
                                 f"Mapa de FS - {NOMBRE_METODO[self.metodo]} - {NOMBRE_CONDICION[self.condicion]}")
