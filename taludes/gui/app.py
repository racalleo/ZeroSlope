"""Ventana principal: menús, barra de iconos, barra de dibujo, área de trabajo con tres modos (Modelo, Análisis y
Resultados), explorador, barra de estado y arranque de la aplicación."""

from __future__ import annotations

import os
import sys

from PySide6.QtCore import QSize, QTimer, Qt
from PySide6.QtGui import QAction, QActionGroup, QFont, QKeySequence
from PySide6.QtWidgets import (QApplication, QButtonGroup, QLabel, QLineEdit, QMainWindow, QMenu, QPushButton,
                               QSizePolicy, QSplitter, QStackedWidget, QToolBar, QToolButton, QWidget)

from .. import ayuda as _ayuda, configuracion, unidades, version
from ..documento import Documento
from ..proyecto import proyecto_ejemplo
from . import estilo, iconos, marca, tema
from .qtk import mensajes

FILTRO = f"Talud (*{version.EXTENSION})"
MODOS = (("modelo", "Modelo"), ("analisis", "Análisis"), ("resultados", "Resultados"))
# (herramienta del lienzo, texto, atajo que se muestra)
HERRAMIENTAS = (("seleccionar", "Seleccionar", "Esc"), ("superficie", "Superficie", None),
                ("contacto", "Contacto", None), ("freatico", "Nivel freático", None),
                ("carga_puntual", "Carga puntual", None), ("carga_distribuida", "Carga distribuida", None))
AYUDA_RESULTADOS = "Rueda: acercar. Botón central: desplazar. Clic derecho: menú."
ANCHO_LATERAL = 360
ALTO_EXPLORADOR = {"modelo": 250, "analisis": 200, "resultados": 100}   # alto inicial del explorador en cada modo
FACTOR_ZOOM = 1.25


class EtiquetaElidida(QLabel):
    """Texto de una línea que se recorta con puntos suspensivos si no cabe (el texto completo, en el tooltip)."""

    def __init__(self):
        super().__init__()
        self.completo = ""
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.setMinimumWidth(60)

    def poner(self, texto: str) -> None:
        self.completo = texto
        self.setToolTip(texto)
        self._recortar()

    def resizeEvent(self, e):  # noqa: N802
        super().resizeEvent(e)
        self._recortar()

    def _recortar(self):
        self.setText(self.fontMetrics().elidedText(self.completo, Qt.TextElideMode.ElideRight,
                                                   max(self.width() - 8, 20)))


class App(QMainWindow):
    def __init__(self, documento: Documento | None = None):
        super().__init__()
        if documento is None:
            ejemplo = proyecto_ejemplo()
            ejemplo.unidades = configuracion.cargar()["unidades"]          # la última elegida por el usuario
            documento = Documento(ejemplo)
        self.documento = documento
        self._calculando = False
        self.modo = "modelo"
        self.acciones: dict[str, QAction] = {}
        self._iconos: dict[str, str] = {}
        self.setWindowIcon(marca.icono())
        self.resize(1400, 850)
        self.setMinimumSize(1100, 680)
        # Se pueden sustituir (en las pruebas) para no abrir diálogos reales
        self._preguntar = mensajes.askyesno
        self._pedir_abrir = mensajes.abrir
        self._pedir_guardar = mensajes.guardar
        self._mostrar_datos = lambda: self.dialogo_proyecto.exec()
        self._mostrar_dialogo = lambda d: d.exec()
        # Se puede sustituir (en las pruebas) para no abrir el visor de PDF
        self._abrir_archivo = lambda ruta: os.startfile(ruta)

        self._crear_contenido()
        self._crear_acciones()
        self._crear_barra_estado()
        self._crear_menu()
        self._crear_barras()
        self._crear_area()
        self._conectar()
        self.documento.suscribir(self._al_cambiar)
        tema.suscribir(self._poner_iconos)
        self._poner_iconos()
        self.poner_modo("modelo")
        self._al_cambiar()

    # ------------------------------------------------------------------ contenido: lienzos, paneles y ventanas
    def _crear_contenido(self):
        from .dialogo_proyecto import DialogoProyecto
        from .dialogos.cargas import DialogoCargas
        from .dialogos.estratos import DialogoEstratos
        from .dialogos.materiales import DialogoMateriales
        from .dialogos.memoria import DialogoMemoria
        from .dialogos.modelo import DialogoModelo
        from .dialogos.sismo import DialogoSismo
        from .explorador import Explorador
        from .lienzo_talud import LienzoTalud
        from .panel_analisis import PanelAnalisis
        from .panel_modelo import PanelModelo
        from .panel_resultados import PanelResultados

        d, msj = self.documento, self.mensaje
        self.lienzo_modelo = LienzoTalud(d, msj)
        self.panel_modelo = PanelModelo(d, msj, self.lienzo_modelo)
        self.panel_analisis = PanelAnalisis(d, msj)
        self.panel_resultados = PanelResultados(d, msj, self)
        self.explorador = Explorador(d)

        self.dialogo_proyecto = DialogoProyecto(d, msj, self)
        self.dialogo_materiales = DialogoMateriales(d, self, msj)
        self.dialogo_estratos = DialogoEstratos(d, self, msj)
        self.dialogo_sismo = DialogoSismo(d, self, msj)
        self.dialogo_cargas = DialogoCargas(d, self, msj)
        self.dialogo_modelo = DialogoModelo(d, self, msj)
        self.dialogo_memoria = DialogoMemoria(d, self, msj)
        self.panel_memoria = self.dialogo_memoria.panel
        self.panel_sismo = self.dialogo_sismo.panel

    def _conectar(self):
        self.lienzo_modelo.al_cambiar_herramienta = self._herramienta_cambiada
        self.lienzo_modelo.al_definir = self.definir
        self.panel_analisis.al_calculo_cambia = self._calculo_cambia
        self.panel_analisis.al_resultado = lambda: self.poner_modo("resultados")
        self.panel_analisis.al_ayuda = lambda _texto: self._actualizar_ayuda()
        self.panel_resultados.al_ampliar = self.calcular
        self.panel_resultados.al_vista = self._vista_cambiada
        self.panel_memoria.al_trabajo_cambia = lambda activo: self._calculo_cambia(activo, "memoria")
        self.explorador.al_elegir = self._explorador_elegir
        self.explorador.al_activar = self._explorador_activar
        for lienzo in (self.panel_resultados.lienzo_circulo, self.panel_resultados.lienzo_mapa):
            lienzo.acciones_extra = [("Guardar imagen...", self.panel_resultados.guardar_imagen)]
        self.controles.casilla.toggled.connect(self.acciones["grilla"].setChecked)

    # ------------------------------------------------------------------ acciones
    def _accion(self, clave: str, texto: str, fn, atajo: str | None = None, icono: str | None = None,
                marcable: bool = False, pista: str | None = None, atajo_visible: str | None = None) -> QAction:
        """Crea la acción y la agrega a la ventana (así el atajo funciona aunque no esté en ningún menú).

        `atajo_visible` solo se muestra: la tecla la atiende el lienzo (Esc y Supr no deben robarse a los campos)."""
        a = QAction(f"{texto}\t{atajo_visible}" if atajo_visible else texto, self)
        a.setCheckable(marcable)
        if atajo:
            a.setShortcut(QKeySequence(atajo))
        a.triggered.connect(lambda _c=False: fn())
        pista = pista or texto.rstrip(".")
        tecla = atajo or atajo_visible
        a.setToolTip(f"{pista} ({tecla})" if tecla else pista)
        self.addAction(a)
        self.acciones[clave] = a
        if icono:
            self._iconos[clave] = icono
        return a

    def _crear_acciones(self):
        A = self._accion
        A("nuevo", "Nuevo", self.nuevo, "Ctrl+N", "nuevo")
        A("abrir", "Abrir...", self.abrir, "Ctrl+O", "abrir")
        A("datos", "Datos del proyecto...", self.datos_proyecto, "Ctrl+D")
        A("guardar", "Guardar", self.guardar, "Ctrl+S", "guardar")
        A("guardar_como", "Guardar como...", self.guardar_como, "Ctrl+Shift+S")
        A("salir", "Salir", self.close, "Ctrl+Q")
        A("deshacer", "Deshacer", self.deshacer, "Ctrl+Z", "deshacer")
        A("rehacer", "Rehacer", self.rehacer, "Ctrl+Y", "rehacer")

        A("materiales", "Materiales...", lambda: self.definir("materiales"), "Ctrl+M", "materiales")
        A("estratos", "Estratos (asignación)...", lambda: self.definir("estratos"), "Ctrl+Shift+T", icono="estratos",
          pista="Asignar materiales a los estratos")
        A("sismo", "Norma y sismo...", lambda: self.definir("sismo"), "Ctrl+Shift+E", "sismo")
        A("cargas", "Cargas...", lambda: self.definir("cargas"), "Ctrl+Shift+C", "cargas")
        A("def_modelo", "Modelo (y_fondo, γw)...", lambda: self.definir("modelo"), icono="modelo")

        grupo = QActionGroup(self)
        grupo.setExclusive(True)
        for clave, texto, tecla in HERRAMIENTAS:
            a = A(clave, texto, lambda k=clave: self.elegir_herramienta(k), icono=clave, marcable=True,
                  atajo_visible=tecla)
            grupo.addAction(a)
        self.acciones["seleccionar"].setChecked(True)
        A("borrar", "Borrar", self.borrar_seleccion, icono="borrar", atajo_visible="Supr")
        g = A("grilla", "Ajustar a grilla", lambda: None, "F9", "grilla", marcable=True)
        g.setChecked(True)
        g.toggled.connect(lambda v: self.controles.casilla.setChecked(v))

        A("opciones", "Opciones de análisis", lambda: self.poner_modo("analisis"), "F6", "opciones")
        A("proponer", "Proponer grilla", self.proponer_grilla)
        A("calcular", "Calcular", self.calcular, "F5", "calcular").setIconText("CALCULAR")
        A("cancelar", "Cancelar cálculo", self.cancelar_calculo, icono="cancelar")

        A("ver_modelo", "Mostrar modelo", lambda: self.poner_modo("modelo"))
        A("ver_circulo", "Círculo crítico", lambda: self.ver_resultados("circulo"), "F7", icono="resultados",
          pista="Resultados: círculo crítico")
        A("ver_mapa", "Mapa de FS", lambda: self.ver_resultados("mapa"))
        A("resumen", "Resumen", self.ver_resumen)
        A("dovelas", "Tabla de dovelas...", self.ver_dovelas, "F8", "dovelas")
        A("imagen", "Guardar imagen...", self.guardar_imagen)

        A("memoria", "Generar memoria...", lambda: self.memoria("generar"), "Ctrl+Shift+M", icono="memoria",
          pista="Memoria de cálculo")
        A("perfil", "Perfil de empresa...", lambda: self.memoria("perfil"))

        A("zoom_mas", "Acercar", lambda: self.acercar(FACTOR_ZOOM), "Ctrl++", "zoom_mas")
        A("zoom_menos", "Alejar", lambda: self.acercar(1 / FACTOR_ZOOM), "Ctrl+-", "zoom_menos")
        A("ajustar", "Ajustar vista", self.ajustar_vista, "Ctrl+0", "ajustar")
        e = A("explorador", "Explorador", lambda: None, marcable=True)
        e.setChecked(True)
        e.toggled.connect(lambda v: self.explorador.setVisible(v))
        p = A("lateral", "Panel derecho", lambda: None, marcable=True)
        p.setChecked(True)
        p.toggled.connect(lambda v: self.lateral.setVisible(v))

        self.accion_datos = self.acciones["datos"]
        self.accion_guardar = self.acciones["guardar"]
        self.accion_deshacer = self.acciones["deshacer"]
        self.accion_rehacer = self.acciones["rehacer"]

    def _crear_menu(self):
        mb = self.menuBar()

        def menu(titulo: str, claves) -> QMenu:
            m = mb.addMenu(titulo)
            for clave in claves:
                if clave is None:
                    m.addSeparator()
                else:
                    m.addAction(self.acciones[clave])
            return m

        menu("&Archivo", ("nuevo", "abrir", "datos", None, "guardar", "guardar_como", None, "salir"))
        menu("&Definir", ("materiales", "estratos", "sismo", "cargas", "def_modelo"))
        menu("Di&bujar", (*(h[0] for h in HERRAMIENTAS), None, "borrar", "grilla"))
        menu("A&nalizar", ("opciones", "proponer", None, "calcular", "cancelar"))
        menu("&Resultados", ("ver_modelo", "ver_circulo", "ver_mapa", "resumen", None, "dovelas", "imagen"))
        menu("&Memoria", ("memoria", "perfil"))
        ver = menu("&Ver", ("zoom_mas", "zoom_menos", "ajustar", None))

        menu_tema = ver.addMenu("Tema")
        grupo_tema = QActionGroup(self)
        grupo_tema.setExclusive(True)
        self.acciones_tema = {}
        for nombre, texto in (("claro", "Claro"), ("oscuro", "Oscuro")):
            a = QAction(texto, self)
            a.setCheckable(True)
            a.setChecked(tema.actual().nombre == nombre)
            a.triggered.connect(lambda _c=False, n=nombre: self.poner_tema(n))
            grupo_tema.addAction(a)
            menu_tema.addAction(a)
            self.acciones_tema[nombre] = a
        self.menu_unidades.setTitle("Unidades")
        ver.addMenu(self.menu_unidades)
        ver.addSeparator()
        ver.addAction(self.acciones["explorador"])
        ver.addAction(self.acciones["lateral"])

        ayuda = mb.addMenu("A&yuda")
        self.acciones_ayuda = []
        for titulo, nombre in _ayuda.DOCUMENTOS:
            a = QAction(titulo, self)
            a.triggered.connect(lambda _c=False, n=nombre: self.abrir_ayuda(n))
            ayuda.addAction(a)
            self.acciones_ayuda.append(a)
        ayuda.addSeparator()
        a = QAction(f"Acerca de {marca.PRODUCTO}...", self)
        a.triggered.connect(lambda _c=False: marca.AcercaDe(self).exec())
        ayuda.addAction(a)

    # ------------------------------------------------------------------ barras
    def _crear_barras(self):
        barra = self.barra_iconos = QToolBar("Barra principal")
        barra.setObjectName("barra_iconos")
        barra.setMovable(False)
        barra.setIconSize(QSize(20, 20))
        for clave in ("nuevo", "abrir", "guardar", None, "deshacer", "rehacer", None, "materiales", "sismo",
                      "opciones", "calcular", None, "ver_circulo", "dovelas", "memoria", None, "zoom_mas",
                      "zoom_menos", "ajustar"):
            if clave is None:
                barra.addSeparator()
            else:
                barra.addAction(self.acciones[clave])
        calcular = barra.widgetForAction(self.acciones["calcular"])
        calcular.setObjectName("calcular")
        calcular.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)

        hueco = QWidget()
        hueco.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        barra.addWidget(hueco)
        conmutador = QButtonGroup(self)
        conmutador.setExclusive(True)
        self.botones_modo: dict[str, QToolButton] = {}
        for clave, texto in MODOS:
            b = QToolButton()
            b.setText(texto)
            b.setCheckable(True)
            b.setProperty("modo", "true")
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            b.setToolTip(f"Modo {texto.lower()}")
            b.clicked.connect(lambda _c=False, m=clave: self.poner_modo(m))
            conmutador.addButton(b)
            barra.addWidget(b)
            self.botones_modo[clave] = b
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, barra)

        dibujo = self.barra_dibujo = QToolBar("Dibujar")
        dibujo.setObjectName("barra_dibujo")
        dibujo.setMovable(False)
        dibujo.setIconSize(QSize(20, 20))
        for clave in (*(h[0] for h in HERRAMIENTAS), None, "borrar", "grilla"):
            if clave is None:
                dibujo.addSeparator()
            else:
                dibujo.addAction(self.acciones[clave])
        self.addToolBar(Qt.ToolBarArea.LeftToolBarArea, dibujo)

    def createPopupMenu(self):  # noqa: N802
        return None                                   # las barras no se ocultan con el clic derecho

    def _poner_iconos(self):
        t = tema.actual()
        for clave, nombre in self._iconos.items():
            color = iconos.NEGRO if clave == "calcular" else None
            self.acciones[clave].setIcon(iconos.icono(nombre, t, color=color))

    # ------------------------------------------------------------------ área de trabajo
    def _crear_area(self):
        self.pila_lienzo = QStackedWidget()
        self.pila_lienzo.addWidget(self.lienzo_modelo)
        self.pila_lienzo.addWidget(self.panel_analisis.lienzo)
        self.pila_lienzo.addWidget(self.panel_resultados.vista)
        self.pila_panel = QStackedWidget()
        for panel in (self.panel_modelo, self.panel_analisis, self.panel_resultados):
            self.pila_panel.addWidget(panel)

        self.lateral = QSplitter(Qt.Orientation.Vertical)
        self.lateral.setChildrenCollapsible(False)
        self.lateral.addWidget(self.explorador)
        self.lateral.addWidget(self.pila_panel)
        self.lateral.setStretchFactor(1, 1)
        self.lateral.setSizes([250, 490])
        self.lateral.setMinimumWidth(330)
        # alto del explorador por modo (el del panel del modo activo es el resto); lo que el usuario arrastra se recuerda
        self.alto_explorador = dict(ALTO_EXPLORADOR)
        self.lateral.splitterMoved.connect(self._recordar_alto_explorador)
        self._ajustando_lateral = False

        self.divisor = QSplitter(Qt.Orientation.Horizontal)
        self.divisor.addWidget(self.pila_lienzo)
        self.divisor.addWidget(self.lateral)
        self.divisor.setCollapsible(0, False)
        self.divisor.setStretchFactor(0, 1)
        self.divisor.setSizes([1400 - ANCHO_LATERAL, ANCHO_LATERAL])
        self.setCentralWidget(self.divisor)

    # ------------------------------------------------------------------ barra de estado
    def _crear_barra_estado(self):
        from .controles_estado import ControlesLienzo
        estado = self.statusBar()
        self.etiqueta_ayuda = EtiquetaElidida()
        estado.addWidget(self.etiqueta_ayuda, 1)
        self.controles = ControlesLienzo(
            (self.lienzo_modelo, self.panel_analisis.lienzo), self.mensaje,
            (self.panel_resultados.lienzo_circulo, self.panel_resultados.lienzo_mapa))
        estado.addPermanentWidget(self.controles)
        self._crear_boton_unidades()
        estado.addPermanentWidget(marca.PieDerechos())

    def _crear_boton_unidades(self):
        """Botón de la barra de estado: muestra el sistema de unidades y abre el menú (el mismo de Ver > Unidades)."""
        self.boton_unidades = QPushButton()
        self.boton_unidades.setObjectName("estado_unidades")
        self.boton_unidades.setFlat(True)
        self.boton_unidades.setCursor(Qt.CursorShape.PointingHandCursor)
        self.boton_unidades.setToolTip("Sistema de unidades: pulse para cambiarlo")
        self.menu_unidades = QMenu(self)
        self.acciones_unidades = {}
        for clave in unidades.SISTEMAS:
            a = QAction(unidades.texto_sistema(clave), self)
            a.setCheckable(True)
            a.triggered.connect(lambda _c=False, k=clave: self.poner_unidades(k))
            self.menu_unidades.addAction(a)
            self.acciones_unidades[clave] = a
        self.boton_unidades.clicked.connect(self._menu_unidades)
        self.statusBar().addPermanentWidget(self.boton_unidades)

    def _menu_unidades(self):
        if not self._calculando:
            self.menu_unidades.exec(self.boton_unidades.mapToGlobal(self.boton_unidades.rect().topLeft()))

    def poner_unidades(self, clave: str):
        """Cambia el sistema de unidades de presentación (se puede deshacer) y lo recuerda para proyectos nuevos."""
        if self._calculando:
            return
        self.documento.editar("Cambiar unidades", lambda p: p.poner_unidades(clave))
        configuracion.actualizar(unidades=clave)

    def mensaje(self, texto: str, ms: int = 6000):
        self.statusBar().showMessage(texto, ms)

    def _actualizar_ayuda(self):
        if self.modo == "modelo":
            texto = self.lienzo_modelo.AYUDA[self.lienzo_modelo.herramienta]
        elif self.modo == "analisis":
            texto = self.panel_analisis.texto_ayuda
        else:
            texto = AYUDA_RESULTADOS
        self.etiqueta_ayuda.poner(texto)

    # ------------------------------------------------------------------ modos
    def _hay_modo_resultados(self) -> bool:
        d = self.documento
        return d.resultado is not None or d.resultado_desactualizado

    def poner_modo(self, modo: str) -> bool:
        """Cambia el área de trabajo: "modelo", "analisis" o "resultados". Devuelve False si no se puede."""
        indice = [m for m, _ in MODOS].index(modo)
        posible = not (self._calculando and modo != "analisis")
        if posible and modo == "resultados" and not self._hay_modo_resultados():
            self.mensaje("Aún no hay resultados: calcule con F5.")
            posible = False
        if not posible:
            self.botones_modo[self.modo].setChecked(True)
            return False
        if self.modo == "modelo" and modo != "modelo":
            self.lienzo_modelo.cancelar_trazado()
        self.modo = modo
        self.pila_lienzo.setCurrentIndex(indice)
        self.pila_panel.setCurrentIndex(indice)
        self.botones_modo[modo].setChecked(True)
        self._repartir_lateral()
        self.controles.coordenadas(None, None)
        self._actualizar_ayuda()
        self._actualizar_acciones()
        return True

    def _repartir_lateral(self):
        """El panel del modo activo tiene prioridad: el explorador toma el alto que le toca a ese modo."""
        if not self.explorador.isVisible() and self.explorador.isHidden():
            return
        total = sum(self.lateral.sizes()) or self.lateral.height()
        alto = max(0, min(self.alto_explorador.get(self.modo, 250), total - 120))
        self._ajustando_lateral = True
        try:
            self.lateral.setSizes([alto, total - alto])
        finally:
            self._ajustando_lateral = False

    def _recordar_alto_explorador(self, *_):
        if not self._ajustando_lateral:
            self.alto_explorador[self.modo] = self.lateral.sizes()[0]

    def lienzo_actual(self):
        """El lienzo que se ve en el área de trabajo (None si solo hay un cartel)."""
        if self.modo == "modelo":
            return self.lienzo_modelo
        if self.modo == "analisis":
            return self.panel_analisis.lienzo
        return self.panel_resultados.lienzo_actual()

    def acercar(self, factor: float):
        lienzo = self.lienzo_actual()
        if lienzo is not None:
            lienzo.acercar(factor)

    def ajustar_vista(self):
        lienzo = self.lienzo_actual()
        if lienzo is not None:
            lienzo.ajustar_vista()

    # ------------------------------------------------------------------ dibujo
    def elegir_herramienta(self, nombre: str):
        if self._calculando or not self.poner_modo("modelo"):
            return
        self.lienzo_modelo.set_herramienta(nombre)
        self.lienzo_modelo.setFocus()

    def _herramienta_cambiada(self, nombre: str):
        self.acciones[nombre].setChecked(True)
        self._actualizar_ayuda()

    def borrar_seleccion(self):
        lienzo = self.lienzo_modelo
        if self._calculando or self.modo != "modelo":
            return
        if lienzo.sel_punto is None and lienzo.sel_carga is None:
            self.mensaje("Seleccione primero un vértice o una carga en el dibujo.")
            return
        lienzo.borrar_seleccion()

    # ------------------------------------------------------------------ definir
    def definir(self, nombre: str, dato=None):
        """Abre una ventana de definición: materiales, estratos, sismo, cargas, modelo o memoria."""
        if self._calculando:
            return
        self._confirmar_edicion()
        d = getattr(self, f"dialogo_{nombre}")
        if nombre in ("materiales", "estratos") and dato is not None:
            d.seleccionar(dato)
        elif nombre == "cargas":
            carga = dato if dato is not None else self.lienzo_modelo.sel_carga
            if carga is not None:
                d.seleccionar(carga)
        self._mostrar_dialogo(d)

    def memoria(self, que: str = "generar"):
        d = self.dialogo_memoria
        d.elegir(d.EMPRESA if que == "perfil" else d.CONTENIDO)
        self.definir("memoria")

    # ------------------------------------------------------------------ explorador
    def _explorador_elegir(self, clave: tuple):
        """Un clic: selecciona en el dibujo y en el panel lo que sea geometría, estrato o carga."""
        if self._calculando or not clave:
            return
        tipo = clave[0]
        if tipo not in ("superficie", "contacto", "freatico", "estrato", "carga"):
            return
        self.poner_modo("modelo")
        self.lienzo_modelo.set_herramienta("seleccionar")
        if tipo == "estrato":
            self.lienzo_modelo.seleccionar(estrato=clave[1])
        elif tipo == "carga":
            self.lienzo_modelo.seleccionar(carga=(clave[1], clave[2]))
        elif tipo != "freatico" or self.documento.proyecto.nivel_freatico is not None:
            self.panel_modelo.elegir_linea(clave)

    def _explorador_activar(self, clave: tuple):
        """Doble clic: abre la ventana de definición o el modo que corresponde."""
        if self._calculando or not clave:
            return
        tipo = clave[0]
        grupo = clave[1] if tipo == "grupo" else None
        if tipo in ("superficie", "contacto", "freatico") or grupo in ("geometria", "contactos"):
            if self.poner_modo("modelo") and tipo == "freatico" and self.documento.proyecto.nivel_freatico is None:
                self.panel_modelo.elegir_linea(clave)
        elif tipo == "estrato" or grupo == "estratos":
            self.definir("estratos", clave[1] if tipo == "estrato" else None)
        elif tipo == "material" or grupo == "materiales":
            self.definir("materiales", clave[1] if tipo == "material" else None)
        elif tipo == "carga" or grupo == "cargas":
            self.definir("cargas", (clave[1], clave[2]) if tipo == "carga" else None)
        elif tipo == "norma":
            self.definir("sismo")
        elif tipo == "analisis":
            self.poner_modo("analisis")
        elif tipo == "resultados":
            self.poner_modo("resultados")

    # ------------------------------------------------------------------ cálculo y resultados
    def _confirmar_edicion(self):
        """Confirma lo que se esté escribiendo en un campo (los atajos y la barra no le quitan el foco)."""
        w = QApplication.focusWidget()
        if isinstance(w, QLineEdit):
            w.clearFocus()

    def calcular(self):
        if self._calculando:
            return
        self._confirmar_edicion()
        self.poner_modo("analisis")
        self.panel_analisis.calcular()

    def cancelar_calculo(self):
        self.panel_analisis.cancelar()

    def proponer_grilla(self):
        if not self._calculando and self.poner_modo("analisis"):
            self.panel_analisis.proponer()

    def ver_resultados(self, vista: str):
        if self.poner_modo("resultados"):
            self.panel_resultados.ver(vista)

    def ver_resumen(self):
        if self.poner_modo("resultados"):
            self.panel_resultados.abrir_resumen()

    def ver_dovelas(self):
        if not self._calculando:
            self.panel_resultados.abrir_dovelas()

    def guardar_imagen(self):
        if self.poner_modo("resultados"):
            self.panel_resultados.guardar_imagen()

    def _vista_cambiada(self):
        if hasattr(self, "controles"):
            self.controles.coordenadas(None, None)

    def _calculo_cambia(self, activo: bool, origen: str = "analisis"):
        """Mientras corre el cálculo (o la generación de la memoria) no se edita el proyecto: menús, iconos, atajos,
        explorador y ventanas quedan bloqueados."""
        self._calculando = activo
        if activo and origen == "analisis":
            self.poner_modo("analisis")
        self.explorador.setEnabled(not activo)
        for w in self.panel_resultados.ventanas():
            w.setEnabled(not activo)
        self.boton_unidades.setEnabled(not activo)
        self.menu_unidades.menuAction().setEnabled(not activo)
        self._al_cambiar()

    # ------------------------------------------------------------------ temas y ayuda
    def poner_tema(self, nombre: str):
        """Cambia el tema de color en vivo (ventana, diálogos, iconos y lienzos) y lo recuerda para la próxima vez."""
        t = tema.poner(nombre)
        self.acciones_tema[t.nombre].setChecked(True)
        estilo.aplicar_tema(QApplication.instance(), t)
        configuracion.actualizar(tema=t.nombre)

    def abrir_ayuda(self, nombre: str):
        """Abre un PDF de la carpeta de ayuda; si falta, avisa en español."""
        ruta = _ayuda.carpeta() / nombre
        if not ruta.is_file():
            mensajes.showerror("Ayuda", f"No se encontró el documento:\n{ruta}", self)
            return
        try:
            self._abrir_archivo(str(ruta))
        except OSError as e:
            mensajes.showerror("Ayuda", f"No se pudo abrir el documento:\n{ruta}\n{e}", self)

    # ------------------------------------------------------------------ estado de la ventana
    def titulo(self) -> str:
        nombre = os.path.basename(self.documento.ruta) if self.documento.ruta else "Sin título"
        return f"{marca.PRODUCTO} - {nombre}{'*' if self.documento.modificado else ''}"

    def _al_cambiar(self):
        d = self.documento
        self.setWindowTitle(self.titulo())
        for accion, nombre, base, tecla in ((self.accion_deshacer, d.nombre_deshacer, "Deshacer", "Ctrl+Z"),
                                            (self.accion_rehacer, d.nombre_rehacer, "Rehacer", "Ctrl+Y")):
            texto = f"{base} {nombre}" if nombre else base
            accion.setText(texto)
            accion.setToolTip(f"{texto} ({tecla})")
        sistema = d.proyecto.unidades
        self.boton_unidades.setText(unidades.texto_sistema(sistema))
        for clave, a in self.acciones_unidades.items():
            a.setChecked(clave == sistema)
        if self.modo == "resultados" and not self._hay_modo_resultados():
            self.poner_modo("modelo")
        else:
            self._actualizar_acciones()

    def _actualizar_acciones(self):
        """Qué se puede hacer según el modo, el resultado y si hay un cálculo en curso."""
        d, libre = self.documento, not self._calculando
        hay = d.resultado is not None

        def activar(valor: bool, *claves):
            for clave in claves:
                self.acciones[clave].setEnabled(valor)

        activar(libre, "nuevo", "abrir", "datos", "materiales", "estratos", "sismo", "cargas", "def_modelo",
                "opciones", "proponer", "calcular", "memoria", "perfil", "ver_modelo")
        dibujando = libre and self.modo == "modelo"
        activar(dibujando, *(h[0] for h in HERRAMIENTAS), "borrar", "grilla")
        activar(self.panel_analisis.calculando, "cancelar")
        activar(libre and self._hay_modo_resultados(), "ver_circulo")
        activar(libre and hay and self.panel_resultados.hay_mapa, "ver_mapa")
        activar(libre and hay, "resumen", "dovelas", "imagen")
        activar(libre and d.puede_deshacer, "deshacer")
        activar(libre and d.puede_rehacer, "rehacer")
        for clave, b in self.botones_modo.items():
            b.setEnabled(libre if clave != "resultados" else libre and self._hay_modo_resultados())

    # ------------------------------------------------------------------ archivo
    def deshacer(self):
        if not self._calculando:
            self.documento.deshacer()

    def rehacer(self):
        if not self._calculando:
            self.documento.rehacer()

    def _continuar_sin_perder(self) -> bool:
        """True si no hay cambios o el usuario acepta descartarlos."""
        if not self.documento.modificado:
            return True
        return bool(self._preguntar("Cambios sin guardar",
                                    "El proyecto tiene cambios sin guardar. ¿Desea continuar y perderlos?",
                                    parent=self))

    def datos_proyecto(self):
        """Abre la ventana Datos del proyecto."""
        if not self._calculando:
            self._mostrar_datos()

    def nuevo(self):
        if self._calculando:
            return
        self._confirmar_edicion()
        if self._continuar_sin_perder():
            self.documento.nuevo(configuracion.cargar()["unidades"])
            self.poner_modo("modelo")
            self.mensaje("Proyecto nuevo.")
            self.datos_proyecto()

    def abrir(self):
        self._confirmar_edicion()
        if self._calculando or not self._continuar_sin_perder():
            return
        ruta = self._pedir_abrir(self, "Abrir proyecto", FILTRO)
        if not ruta:
            return
        try:
            self.documento.abrir(ruta)
        except (ValueError, OSError) as e:
            mensajes.showerror("No se pudo abrir", str(e), parent=self)
            return
        self.poner_modo("modelo")
        self.mensaje(f"Abierto: {ruta}")

    def guardar(self) -> bool:
        self._confirmar_edicion()
        if not self.documento.ruta:
            return self.guardar_como()
        return self._guardar_en(None)

    def guardar_como(self) -> bool:
        ruta = self._pedir_guardar(self, "Guardar proyecto", FILTRO, self.documento.ruta or "")
        if not ruta:
            return False
        if not ruta.lower().endswith(version.EXTENSION):
            ruta += version.EXTENSION
        return self._guardar_en(ruta)

    def _guardar_en(self, ruta: str | None) -> bool:
        try:
            self.documento.guardar(ruta)
        except (ValueError, OSError) as e:
            mensajes.showerror("No se pudo guardar", str(e), parent=self)
            return False
        self.mensaje(f"Guardado: {self.documento.ruta}")
        return True

    def closeEvent(self, e):  # noqa: N802
        if self._continuar_sin_perder():
            self.panel_analisis.esperar_fin()            # un cálculo en curso se cancela antes de cerrar
            self.panel_memoria.esperar_fin()
            e.accept()
        else:
            e.ignore()


def crear_aplicacion() -> QApplication:
    marca.registrar_en_windows()
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName(marca.PROGRAMA)
    app.setOrganizationName(marca.EMPRESA)
    app.setWindowIcon(marca.icono())
    # El tema es el elegido por el usuario (claro por omisión), aunque Windows esté en modo oscuro
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 9))
    estilo.aplicar_tema(app, tema.poner(configuracion.cargar()["tema"]))
    return app


def main():
    qapp = crear_aplicacion()
    inicio = marca.pantalla_inicio()
    inicio.show()
    qapp.processEvents()
    ventana = App()
    ventana.show()
    inicio.finish(ventana)
    QTimer.singleShot(0, ventana.datos_proyecto)            # el diálogo se abre con el ejemplo ya cargado
    sys.exit(qapp.exec())
