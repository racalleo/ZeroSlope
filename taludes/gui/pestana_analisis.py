"""Pestaña Análisis: modo (búsqueda o círculo definido), grilla, tangencias, opciones, y el botón Calcular."""

from __future__ import annotations

from dataclasses import asdict

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QComboBox, QHBoxLayout, QLabel, QLineEdit, QProgressBar, QPushButton,
                               QVBoxLayout, QWidget)

from .. import calculo
from ..formato import a_numero, num_corto
from ..motor.busqueda import grilla_propuesta
from . import estilo
from .lienzo_analisis import LienzoAnalisis
from .trabajo import Trabajo

MODOS = (("busqueda", "Búsqueda del círculo crítico"), ("circulo", "Círculo definido"))
VARIANTES = (("clasica", "Clásica"), ("hvorslev", "Hvorslev"))
NOTA_VARIANTE = {"clasica": "Clásica: presión de poros u·Δl en la base (la de Slide y GeoStudio).",
                 "hvorslev": "Hvorslev: presión de poros u·Δl·cos²α, la del informe de la PUCE."}
ROJO_SUAVE = "background:#fdecea; color:#922b21; border:1px solid #e6a9a1; border-radius:6px; padding:6px 8px;"
VERDE_SUAVE = "background:#e9f7ef; color:#145a32; border:1px solid #b6e3c8; border-radius:6px; padding:6px 8px;"
GRIS_SUAVE = "background:#f4f4f4; color:#444444; border:1px solid #dddddd; border-radius:6px; padding:6px 8px;"
# (clave del campo, etiqueta, grupo, campo del diccionario, entero)
CAMPOS_GRUPO = (
    ("g_x_min", "x mín (m)", "grilla", "x_min", False), ("g_x_max", "x máx (m)", "grilla", "x_max", False),
    ("g_y_min", "y mín (m)", "grilla", "y_min", False), ("g_y_max", "y máx (m)", "grilla", "y_max", False),
    ("g_nx", "centros en x", "grilla", "nx", True), ("g_ny", "centros en y", "grilla", "ny", True),
    ("t_y_min", "y mín (m)", "tangencias", "y_min", False), ("t_y_max", "y máx (m)", "tangencias", "y_max", False),
    ("t_pasos", "niveles", "tangencias", "pasos", True),
    ("c_xc", "x del centro (m)", "circulo", "xc", False), ("c_yc", "y del centro (m)", "circulo", "yc", False),
    ("c_R", "radio R (m)", "circulo", "R", False),
)


def _entero(texto: str, nombre: str) -> int:
    v = a_numero(texto, nombre)
    if v != int(v):
        raise ValueError(f"{nombre}: «{texto}» debe ser un número entero")
    return int(v)


class PestanaAnalisis(QWidget):
    def __init__(self, documento, mensaje):
        super().__init__()
        self.documento = documento
        self.mensaje = mensaje
        self._refrescando = False
        self._trabajo: Trabajo | None = None
        self._saltar = False
        self._enviado = None                                  # copia del proyecto que se está calculando
        self.al_resultado = None                              # () al terminar un cálculo útil (salta a Resultados)
        self.al_calculo_cambia = None                         # (bool) al empezar y terminar un cálculo
        self.campos: dict[str, QLineEdit] = {}
        self._texto_puesto: dict[str, str] = {}

        raiz = QHBoxLayout(self)
        raiz.setContentsMargins(6, 6, 6, 6)

        col = QWidget()
        col.setFixedWidth(400)
        cl = QVBoxLayout(col)
        cl.setContentsMargins(0, 0, 0, 0)
        izq, lay = estilo.columna_izquierda(400)
        cl.addWidget(izq, 1)
        raiz.addWidget(col)
        self.panel_datos = izq

        g, gl = estilo.grupo("Modo de análisis")
        self.combo_modo = QComboBox()
        for clave, texto in MODOS:
            self.combo_modo.addItem(texto, clave)
        self.combo_modo.activated.connect(self._modo_elegido)
        gl.addWidget(self.combo_modo, 0, 0)
        lay.addWidget(g)

        self.grupo_grilla, gl = estilo.grupo("Grilla de centros")
        self._campos_en(gl, "grilla", columnas=2)
        lay.addWidget(self.grupo_grilla)

        self.grupo_tang, gl = estilo.grupo("Niveles de tangencia")
        self._campos_en(gl, "tangencias", columnas=2)
        lay.addWidget(self.grupo_tang)

        self.fila_proponer = QWidget()
        fl = QHBoxLayout(self.fila_proponer)
        fl.setContentsMargins(0, 0, 0, 0)
        self.boton_proponer = QPushButton("Proponer")
        self.boton_proponer.setToolTip("Vuelve a la grilla y las tangencias propuestas según la geometría")
        self.boton_proponer.clicked.connect(self.proponer)
        fl.addWidget(self.boton_proponer)
        self.nota_propuesta = estilo.nota("")
        fl.addWidget(self.nota_propuesta, 1)
        lay.addWidget(self.fila_proponer)

        self.grupo_circulo, gl = estilo.grupo("Círculo definido")
        self._campos_en(gl, "circulo", columnas=1)
        gl.addWidget(estilo.nota("También se mueve en el dibujo: el centro se arrastra y el cuadro verde de la "
                                 "derecha cambia el radio."), 3, 0, 1, 2)
        lay.addWidget(self.grupo_circulo)

        g, gl = estilo.grupo("Opciones")
        gl.addWidget(QLabel("Dovelas"), 0, 0)
        self.campos["n_dovelas"] = self._linea("n_dovelas", gl, 0, entero=True)
        gl.addWidget(QLabel("Fellenius"), 1, 0)
        self.combo_variante = QComboBox()
        for clave, texto in VARIANTES:
            self.combo_variante.addItem(texto, clave)
        self.combo_variante.activated.connect(self._variante_elegida)
        gl.addWidget(self.combo_variante, 1, 1)
        self.nota_variante = estilo.nota("")
        gl.addWidget(self.nota_variante, 2, 0, 1, 2)
        gl.addWidget(QLabel("Profundidad mínima (m)"), 3, 0)
        self.campos["profundidad_min"] = self._linea("profundidad_min", gl, 3)
        gl.addWidget(QLabel("Peso mínimo (tonf/m)"), 4, 0)
        self.campos["peso_min"] = self._linea("peso_min", gl, 4)
        self.casilla_refinar = QCheckBox("Refinar alrededor del crítico")
        self.casilla_refinar.clicked.connect(self._refinar_cambiado)
        gl.addWidget(self.casilla_refinar, 5, 0, 1, 2)
        gl.setColumnStretch(1, 1)
        lay.addWidget(g)
        lay.addStretch(1)

        acciones = QWidget()
        al = QVBoxLayout(acciones)
        al.setContentsMargins(8, 4, 10, 0)
        al.setSpacing(4)
        fila = QHBoxLayout()
        self.boton_calcular = QPushButton("Calcular")
        self.boton_calcular.setProperty("primario", True)
        self.boton_calcular.setMinimumHeight(32)
        self.boton_calcular.clicked.connect(self.calcular)
        self.boton_cancelar = QPushButton("Cancelar")
        self.boton_cancelar.setMinimumHeight(32)
        self.boton_cancelar.setEnabled(False)
        self.boton_cancelar.clicked.connect(self.cancelar)
        fila.addWidget(self.boton_calcular, 2)
        fila.addWidget(self.boton_cancelar, 1)
        al.addLayout(fila)
        self.barra = QProgressBar()
        self.barra.setRange(0, 1000)
        self.barra.setTextVisible(True)
        self.barra.setFixedHeight(16)
        self.barra.setStyleSheet("QProgressBar { border:1px solid #c8c8c8; border-radius:4px; background:#ffffff; "
                                 "text-align:center; font-size:8pt; } "
                                 f"QProgressBar::chunk {{ background:{estilo.VERDE}; border-radius:3px; }}")
        self.barra.hide()
        al.addWidget(self.barra)
        self.estado = QLabel("")
        self.estado.setWordWrap(True)
        self.estado.hide()
        al.addWidget(self.estado)
        cl.addWidget(acciones)

        # derecha: el dibujo
        der = QWidget()
        dl = QVBoxLayout(der)
        dl.setContentsMargins(0, 0, 0, 0)
        dl.setSpacing(4)
        self.ayuda = estilo.nota("")
        self.ayuda.setWordWrap(False)
        dl.addWidget(self.ayuda)
        self.lienzo = LienzoAnalisis(documento, mensaje)
        dl.addWidget(estilo.tarjeta(self.lienzo), 1)
        pie = QHBoxLayout()
        self.etiqueta_coord = QLabel("")
        self.etiqueta_coord.setMinimumWidth(190)
        pie.addWidget(self.etiqueta_coord)
        self.casilla_ajuste = QCheckBox("Ajustar a grilla")
        self.casilla_ajuste.setChecked(True)
        self.casilla_ajuste.toggled.connect(lambda v: setattr(self.lienzo, "ajuste", v))
        pie.addWidget(self.casilla_ajuste)
        pie.addWidget(QLabel("Paso"))
        self.campo_paso = QLineEdit("0.5")
        self.campo_paso.setFixedWidth(52)
        self.campo_paso.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.campo_paso.editingFinished.connect(self._paso)
        pie.addWidget(self.campo_paso)
        pie.addWidget(QLabel("m"))
        boton_vista = QPushButton("Ajustar vista")
        boton_vista.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        boton_vista.clicked.connect(self.lienzo.ajustar_vista)
        pie.addWidget(boton_vista)
        pie.addStretch(1)
        dl.addLayout(pie)
        raiz.addWidget(der, 1)
        self.lienzo.al_coordenadas = self._coordenadas

        documento.suscribir(self._refrescar)
        self._refrescar()

    # ------------------------------------------------------------------ construcción
    def _linea(self, clave: str, gl, fila: int, entero: bool = False, col: int = 1) -> QLineEdit:
        e = QLineEdit()
        e.setAlignment(Qt.AlignmentFlag.AlignRight)
        e.setFixedWidth(84)
        e.editingFinished.connect(lambda k=clave, i=entero: self._campo_terminado(k, i))
        gl.addWidget(e, fila, col)
        return e

    def _campos_en(self, gl, grupo: str, columnas: int):
        fila = 0
        pos = 0
        for clave, etiqueta, g, _campo, entero in CAMPOS_GRUPO:
            if g != grupo:
                continue
            f, c = divmod(pos, columnas)
            gl.addWidget(QLabel(etiqueta), f, c * 2)
            self.campos[clave] = self._linea(clave, gl, f, entero, col=c * 2 + 1)
            pos += 1
            fila = f
        gl.setColumnStretch(columnas * 2 - 1, 1)

    # ------------------------------------------------------------------ edición
    @property
    def _proyecto(self):
        return self.documento.proyecto

    @property
    def calculando(self) -> bool:
        return self._trabajo is not None

    def _editar(self, descripcion: str, fn) -> bool:
        try:
            self.documento.editar(descripcion, fn)
        except ValueError as e:
            self.mensaje(str(e))
            self._refrescar(forzar=True)
            return False
        return True

    def _modo_elegido(self, _i=None):
        modo = self.combo_modo.currentData()

        def aplicar(p):
            if modo == "circulo" and p.analisis["circulo"] is None:
                p.poner_analisis(modo=modo, circulo=self._circulo_inicial(p))
            else:
                p.poner_analisis(modo=modo)

        self._editar("Cambiar modo de análisis", aplicar)

    @staticmethod
    def _circulo_inicial(p) -> dict | None:
        """Círculo de partida razonable (centro de la grilla propuesta y tangente al nivel medio)."""
        try:
            g, t = grilla_propuesta(p.a_modelo())
        except ValueError:
            return None
        xc, yc = (g.x_min + g.x_max) / 2, (g.y_min + g.y_max) / 2
        return {"xc": round(xc, 2), "yc": round(yc, 2), "R": round(yc - (t.y_min + t.y_max) / 2, 2)}

    def _campo_terminado(self, clave: str, entero: bool):
        if self._refrescando:
            return
        w = self.campos[clave]
        if w.text() == self._texto_puesto.get(clave):
            return                                              # el usuario solo pasó por el campo
        info = next((c for c in CAMPOS_GRUPO if c[0] == clave), None)
        try:
            if info is not None:
                _, etiqueta, grupo, campo, es_entero = info
                v = _entero(w.text(), etiqueta) if es_entero else a_numero(w.text(), etiqueta)
                self._poner_grupo(grupo, campo, v)
                return
            if clave == "n_dovelas":
                v = _entero(w.text(), "Dovelas")
            else:
                v = a_numero(w.text(), "Profundidad mínima" if clave == "profundidad_min" else "Peso mínimo")
        except ValueError as e:
            self.mensaje(str(e))
            self._refrescar(forzar=True)
            return
        self._editar("Cambiar opción de análisis", lambda p: p.poner_analisis(**{clave: v}))

    def _poner_grupo(self, grupo: str, campo: str, valor):
        """Cambia un campo de la grilla, las tangencias o el círculo conservando los demás (efectivos)."""
        p = self._proyecto
        if grupo == "circulo":
            base = dict(p.analisis["circulo"]) if p.analisis["circulo"] else {"xc": 0.0, "yc": 0.0, "R": 1.0}
        else:
            try:
                g, t = calculo.grilla_efectiva(p)
            except ValueError as e:
                self.mensaje(str(e))
                self._refrescar(forzar=True)
                return
            base = asdict(g if grupo == "grilla" else t)
        base[campo] = valor
        clave = {"grilla": "grilla", "tangencias": "tangencias", "circulo": "circulo"}[grupo]
        self._editar("Editar análisis", lambda q: q.poner_analisis(**{clave: base}))

    def _variante_elegida(self, _i=None):
        v = self.combo_variante.currentData()
        self._editar("Cambiar variante de Fellenius", lambda p: p.poner_analisis(variante=v))

    def _refinar_cambiado(self, valor: bool):
        self._editar("Cambiar refinamiento", lambda p: p.poner_analisis(refinar=bool(valor)))

    def proponer(self):
        """Borra los valores explícitos de grilla y tangencias: vuelve a la propuesta automática."""
        self._editar("Proponer grilla", lambda p: p.poner_analisis(grilla=None, tangencias=None))

    def _paso(self):
        try:
            v = a_numero(self.campo_paso.text(), "El paso")
            if v <= 0:
                raise ValueError("El paso debe ser mayor que 0")
        except ValueError as e:
            self.campo_paso.setText(f"{self.lienzo.paso:g}")
            self.mensaje(str(e))
            return
        self.lienzo.paso = v
        self.lienzo.redibujar()

    def _coordenadas(self, x, y):
        self.etiqueta_coord.setText("" if x is None else f"x = {x:.2f} m   y = {y:.2f} m")

    # ------------------------------------------------------------------ refresco
    def _refrescar(self, forzar: bool = False):
        if self._refrescando:
            return
        self._refrescando = True
        try:
            p = self._proyecto
            a = p.analisis
            self.combo_modo.setCurrentIndex(self.combo_modo.findData(a["modo"]))
            busqueda = a["modo"] == "busqueda"
            self.grupo_grilla.setVisible(busqueda)
            self.grupo_tang.setVisible(busqueda)
            self.fila_proponer.setVisible(busqueda)
            self.grupo_circulo.setVisible(not busqueda)
            self.ayuda.setText(
                "Arrastre las esquinas de la grilla de centros para cambiar su tamaño, o su interior para moverla."
                if busqueda else
                "Arrastre el centro del círculo; el cuadro verde de la derecha cambia el radio.")
            valores: dict[str, str] = {}
            explicito = a["grilla"] is not None or a["tangencias"] is not None
            if busqueda:
                try:
                    g, t = calculo.grilla_efectiva(p)
                except ValueError:
                    g = t = None
                if g is not None:
                    for clave, _e, grupo, campo, _i in CAMPOS_GRUPO:
                        if grupo == "grilla":
                            valores[clave] = num_corto(getattr(g, campo), 3)
                        elif grupo == "tangencias":
                            valores[clave] = num_corto(getattr(t, campo), 3)
                self.nota_propuesta.setText("Valores definidos por usted." if explicito
                                            else "Propuesta automática según la geometría.")
            c = a["circulo"]
            for clave, _e, grupo, campo, _i in CAMPOS_GRUPO:
                if grupo == "circulo":
                    valores[clave] = num_corto(c[campo], 3) if c else ""
            valores["n_dovelas"] = str(a["n_dovelas"])
            valores["profundidad_min"] = num_corto(a["profundidad_min"], 3)
            valores["peso_min"] = num_corto(a["peso_min"], 3)
            for clave, texto in valores.items():
                self.campos[clave].setText(texto)
                self._texto_puesto[clave] = texto
            self.combo_variante.setCurrentIndex(self.combo_variante.findData(a["variante"]))
            self.nota_variante.setText(NOTA_VARIANTE[a["variante"]])
            self.casilla_refinar.setChecked(a["refinar"])
            self.casilla_refinar.setEnabled(busqueda)
        finally:
            self._refrescando = False

    # ------------------------------------------------------------------ cálculo
    def _mostrar_estado(self, texto: str, tipo: str = "info"):
        self.estado.setStyleSheet({"error": ROJO_SUAVE, "ok": VERDE_SUAVE}.get(tipo, GRIS_SUAVE))
        self.estado.setText(texto)
        self.estado.setVisible(bool(texto))

    def calcular(self):
        if self.calculando:
            return
        p = self._proyecto
        try:
            calculo.configurar(p)                               # valida antes de abrir el hilo
        except ValueError as e:
            texto = str(e)
            self._mostrar_estado("No se puede calcular: " + texto[0].lower() + texto[1:], "error")
            self.mensaje(texto)
            return
        self._enviado = p.copia()
        t = Trabajo(p)
        self._trabajo = t
        t.progreso.connect(self._al_progresar)
        t.terminado.connect(self._al_terminar)
        t.fallo.connect(self._al_fallar)
        t.hilo.finished.connect(self._al_finalizar)
        self._bloquear(True)
        self.barra.setValue(0)
        self.barra.setFormat("%p %")
        self.barra.show()
        self._mostrar_estado("Calculando: primero la condición estática y luego la pseudo-estática...")
        t.iniciar()

    def cancelar(self):
        if self._trabajo is not None:
            self._trabajo.cancelar()
            self.boton_cancelar.setEnabled(False)
            self._mostrar_estado("Cancelando...")

    def _bloquear(self, activo: bool):
        self.panel_datos.setEnabled(not activo)
        self.lienzo.bloqueado = activo
        self.boton_calcular.setEnabled(not activo)
        self.boton_cancelar.setEnabled(activo)
        self.campo_paso.setEnabled(not activo)
        if self.al_calculo_cambia:
            self.al_calculo_cambia(activo)

    def _al_progresar(self, fraccion: float):
        self.barra.setValue(int(round(fraccion * 1000)))
        self.barra.setFormat(f"{fraccion * 100:.0f} %")

    def _al_terminar(self, resultado):
        if resultado.cancelado:
            self._mostrar_estado("Cálculo cancelado: no se guardaron resultados.")
            return
        if self.documento.proyecto != self._enviado:
            self._mostrar_estado("El proyecto cambió durante el cálculo: calcule de nuevo.", "error")
            return
        self.documento.poner_resultado(resultado)
        self._mostrar_estado("Cálculo terminado.", "ok")
        self._saltar = True                                     # se salta a Resultados al reactivar las pestañas

    def _al_fallar(self, mensaje: str):
        self._mostrar_estado(mensaje, "error")
        self.mensaje(mensaje)

    def _al_finalizar(self):
        self._trabajo = None
        self._enviado = None
        self.barra.hide()
        self._bloquear(False)
        if self._saltar and self.al_resultado:
            self.al_resultado()
        self._saltar = False

    def esperar_fin(self, ms: int = 30000) -> bool:
        """Cancela un cálculo en curso y espera a que termine el hilo (al cerrar la ventana)."""
        t = self._trabajo
        if t is None:
            return True
        t.cancelar()
        return t.esperar(ms)
