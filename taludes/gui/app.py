"""Ventana principal: pestañas, menús, título con cambios sin guardar y arranque de la aplicación."""

from __future__ import annotations

import os
import sys

from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QAction, QActionGroup, QFont, QKeySequence
from PySide6.QtWidgets import QApplication, QMainWindow, QMenu, QPushButton, QTabWidget, QWidget

from .. import ayuda as _ayuda, configuracion, unidades, version
from ..documento import Documento
from ..proyecto import proyecto_ejemplo
from . import estilo, marca, tema
from .qtk import mensajes

FILTRO = f"Talud (*{version.EXTENSION})"


class Pestanas(QTabWidget):
    def select(self, w: QWidget):
        self.setCurrentWidget(w)


class App(QMainWindow):
    def __init__(self, documento: Documento | None = None):
        super().__init__()
        if documento is None:
            ejemplo = proyecto_ejemplo()
            ejemplo.unidades = configuracion.cargar()["unidades"]          # la última elegida por el usuario
            documento = Documento(ejemplo)
        self.documento = documento
        self._calculando = False
        self.setWindowIcon(marca.icono())
        self.resize(1400, 850)
        self.setMinimumSize(1100, 700)
        # Se pueden sustituir (en las pruebas) para no abrir diálogos reales
        self._preguntar = mensajes.askyesno
        self._pedir_abrir = mensajes.abrir
        self._pedir_guardar = mensajes.guardar
        self._mostrar_datos = lambda: self.dialogo_proyecto.exec()

        self._crear_menu()
        self._crear_pestanas()
        self.statusBar().addPermanentWidget(marca.PieDerechos())
        self._crear_boton_unidades()
        self.documento.suscribir(self._al_cambiar)
        self._al_cambiar()

    # ------------------------------------------------------------------ pestañas
    def _crear_pestanas(self):
        self.pestanas = Pestanas()
        self.setCentralWidget(self.pestanas)
        from .pestana_geometria import PestanaGeometria
        from .pestana_analisis import PestanaAnalisis
        from .pestana_materiales import PestanaMateriales
        from .dialogo_proyecto import DialogoProyecto
        from .pestana_memoria import PestanaMemoria
        from .pestana_resultados import PestanaResultados
        from .pestana_sismo import PestanaSismo
        self.dialogo_proyecto = DialogoProyecto(self.documento, self.mensaje, self)
        self.pestana_geometria = PestanaGeometria(self.documento, self.mensaje)
        self.pestana_materiales = PestanaMateriales(self.documento, self.mensaje)
        self.pestana_sismo = PestanaSismo(self.documento, self.mensaje)
        self.pestana_analisis = PestanaAnalisis(self.documento, self.mensaje)
        self.pestana_analisis.al_calculo_cambia = self._calculo_cambia
        self.pestana_resultados = PestanaResultados(self.documento, self.mensaje)
        self.pestana_memoria = PestanaMemoria(self.documento, self.mensaje)
        self.pestana_memoria.al_trabajo_cambia = lambda activo: self._calculo_cambia(activo, self.pestana_memoria)
        self.pestana_analisis.al_resultado = lambda: self.pestanas.setCurrentWidget(self.pestana_resultados)
        self.pestana_resultados.al_ampliar = self._calcular_de_nuevo
        self.pestanas.addTab(self.pestana_geometria, "Geometría")
        self.pestanas.addTab(self.pestana_materiales, "Materiales")
        self.pestanas.addTab(self.pestana_sismo, "Sismo")
        self.pestanas.addTab(self.pestana_analisis, "Análisis")
        self.pestanas.addTab(self.pestana_resultados, "Resultados")
        self.pestanas.addTab(self.pestana_memoria, "Memoria")

    def _calcular_de_nuevo(self):
        """Tras ampliar la grilla desde Resultados: pasa a Análisis y calcula (al terminar vuelve a Resultados)."""
        self.pestanas.setCurrentWidget(self.pestana_analisis)
        self.pestana_analisis.calcular()

    # ------------------------------------------------------------------ unidades (botón de la barra de estado)
    def _crear_boton_unidades(self):
        """Botón en el extremo derecho de la barra de estado: muestra el sistema de unidades y abre el menú."""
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

    def _calculo_cambia(self, activo: bool, activa=None):
        """Mientras corre el cálculo (o la generación de la memoria) solo se puede estar en la pestaña que lo lanzó
        y no se edita el proyecto."""
        activa = activa or self.pestana_analisis
        for i in range(self.pestanas.count()):
            if self.pestanas.widget(i) is not activa:
                self.pestanas.setTabEnabled(i, not activo)
        self._calculando = activo
        self.accion_datos.setEnabled(not activo)
        self.boton_unidades.setEnabled(not activo)
        self._al_cambiar()

    def mensaje(self, texto: str, ms: int = 6000):
        self.statusBar().showMessage(texto, ms)

    # ------------------------------------------------------------------ menús
    def _accion(self, menu, texto: str, fn, atajo=None) -> QAction:
        a = QAction(texto, self)
        if atajo:
            a.setShortcut(QKeySequence(atajo))
        a.triggered.connect(lambda _c=False: fn())
        menu.addAction(a)
        return a

    def _crear_menu(self):
        mb = self.menuBar()
        archivo = mb.addMenu("&Archivo")
        self._accion(archivo, "Nuevo", self.nuevo, "Ctrl+N")
        self._accion(archivo, "Abrir...", self.abrir, "Ctrl+O")
        self.accion_datos = self._accion(archivo, "Datos del proyecto...", self.datos_proyecto, "Ctrl+D")
        archivo.addSeparator()
        self.accion_guardar = self._accion(archivo, "Guardar", self.guardar, "Ctrl+S")
        self._accion(archivo, "Guardar como...", self.guardar_como, "Ctrl+Shift+S")
        archivo.addSeparator()
        self._accion(archivo, "Salir", self.close, "Ctrl+Q")

        editar = mb.addMenu("&Editar")
        self.accion_deshacer = self._accion(editar, "Deshacer", self.deshacer, "Ctrl+Z")
        self.accion_rehacer = self._accion(editar, "Rehacer", self.rehacer, "Ctrl+Y")

        ver = mb.addMenu("&Ver")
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

        ayuda = mb.addMenu("A&yuda")
        # Se puede sustituir (en las pruebas) para no abrir el visor de PDF
        self._abrir_archivo = lambda ruta: os.startfile(ruta)
        self.acciones_ayuda = []
        for titulo, nombre in _ayuda.DOCUMENTOS:
            self.acciones_ayuda.append(self._accion(ayuda, titulo, lambda n=nombre: self.abrir_ayuda(n)))
        ayuda.addSeparator()
        self._accion(ayuda, f"Acerca de {marca.PRODUCTO}...", lambda: marca.AcercaDe(self).exec())

    def poner_tema(self, nombre: str):
        """Cambia el tema de color en vivo (ventana, diálogos y lienzos) y lo recuerda para la próxima vez."""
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
        self.accion_deshacer.setEnabled(d.puede_deshacer and not self._calculando)
        self.accion_deshacer.setText(f"Deshacer {d.nombre_deshacer}" if d.puede_deshacer else "Deshacer")
        self.accion_rehacer.setEnabled(d.puede_rehacer and not self._calculando)
        self.accion_rehacer.setText(f"Rehacer {d.nombre_rehacer}" if d.puede_rehacer else "Rehacer")
        sistema = d.proyecto.unidades
        self.boton_unidades.setText(unidades.texto_sistema(sistema))
        for clave, a in self.acciones_unidades.items():
            a.setChecked(clave == sistema)

    # ------------------------------------------------------------------ acciones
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
        """Abre el diálogo modal Datos del proyecto (los cambios van en vivo al documento)."""
        if not self._calculando:
            self._mostrar_datos()

    def nuevo(self):
        if self._calculando:
            return
        if self._continuar_sin_perder():
            self.documento.nuevo(configuracion.cargar()["unidades"])
            self.mensaje("Proyecto nuevo.")
            self.datos_proyecto()

    def abrir(self):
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
        self.mensaje(f"Abierto: {ruta}")

    def guardar(self) -> bool:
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
            self.pestana_analisis.esperar_fin()            # un cálculo en curso se cancela antes de cerrar
            self.pestana_memoria.esperar_fin()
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
