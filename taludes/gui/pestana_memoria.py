"""Pestaña Memoria: cuatro subpestañas (Empresa, Documento, Textos y adjuntos, Contenido) y la generación del PDF.

Las figuras se generan en el hilo de la interfaz (son widgets) y la compilación LaTeX corre en un hilo aparte que
nunca toca widgets: solo emite señales (mismo patrón que `trabajo.py`).
"""

from __future__ import annotations

import os
import tempfile

from PySide6.QtCore import QObject, Qt, QThread, Signal
from PySide6.QtWidgets import QApplication, QLabel, QPushButton, QTabWidget, QVBoxLayout, QWidget

from .. import memoria
from . import estilo
from .qtk import mensajes
from .subpestanas_memoria import SubContenido, SubDocumento, SubEmpresa, SubTextos

TEXTO_SIN_RESULTADO = "Calcule primero en la pestaña Análisis."


class TrabajoMemoria(QObject):
    """Compila la memoria en un hilo. El hilo no toca widgets: emite `terminado` o `fallo`."""

    terminado = Signal(object)         # ResultadoMemoria
    fallo = Signal(str)                # mensaje en español

    def __init__(self, proyecto, resultado, ruta_pdf: str, figs: dict, opciones, perfil=None, carpeta_perfil=None):
        super().__init__()
        self._args = (proyecto.copia(), resultado, ruta_pdf, figs, opciones)
        self._kw = {"perfil": perfil, "carpeta_perfil": carpeta_perfil}
        self._hilo = QThread()
        self.moveToThread(self._hilo)
        self._hilo.started.connect(self._ejecutar)

    @property
    def hilo(self) -> QThread:
        return self._hilo

    def iniciar(self) -> None:
        self._hilo.start()

    def esperar(self, ms: int = 120000) -> bool:
        return self._hilo.wait(ms)

    def _ejecutar(self) -> None:
        try:
            r = memoria.generar(*self._args, **self._kw)
        except (ValueError, FileNotFoundError, RuntimeError, OSError) as e:
            self.fallo.emit(str(e))
        except Exception as e:                      # un error inesperado no debe tumbar la aplicación
            self.fallo.emit(f"Error inesperado al generar la memoria: {e}")
        else:
            self.terminado.emit(r)
        finally:
            self.moveToThread(QApplication.instance().thread())
            self._hilo.quit()


class PestanaMemoria(QWidget):
    def __init__(self, documento, mensaje, carpeta_perfil=None):
        super().__init__()
        self.documento = documento
        self.mensaje = mensaje
        self.carpeta_perfil = carpeta_perfil          # None = la del usuario; las pruebas inyectan una temporal
        self.al_trabajo_cambia = None                 # (bool) al empezar y terminar la generación
        # Se pueden sustituir (en las pruebas) para no abrir diálogos reales
        self._pedir_guardar = mensajes.guardar
        self._preguntar = mensajes.askyesno
        self._mostrar_error = mensajes.showerror
        self._mostrar_aviso = mensajes.showwarning
        self._abrir = lambda ruta: os.startfile(ruta)       # noqa: S606 (Windows)
        self._trabajo: TrabajoMemoria | None = None
        self.ultimo_pdf: str | None = None
        self._pendiente_abrir: str | None = None

        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(6, 6, 6, 6)
        self.subpestanas = QTabWidget()
        self.sub_empresa = SubEmpresa(carpeta_perfil, mensaje, self._error)
        self.sub_documento = SubDocumento(documento, self._error)
        self.sub_textos = SubTextos(documento, self._error)
        self.sub_contenido = SubContenido()
        for w, nombre in ((self.sub_empresa, "Empresa"), (self.sub_documento, "Documento"),
                          (self.sub_textos, "Textos y adjuntos"), (self.sub_contenido, "Contenido y generación")):
            self.subpestanas.addTab(w, nombre)
        raiz.addWidget(self.subpestanas, 1)

        # accesos que ya usaban la interfaz y las pruebas
        self.campos = self.sub_documento.campos
        self.combo_nivel = self.sub_contenido.combo_nivel
        self.casilla_mapa = self.sub_contenido.casilla_mapa
        self.casilla_dovelas = self.sub_contenido.casilla_dovelas
        self.indice = self.sub_contenido.indice

        self.etiqueta_estado = QLabel("")
        self.etiqueta_estado.setWordWrap(True)
        raiz.addWidget(self.etiqueta_estado)
        self.boton_generar = QPushButton("Generar memoria")
        self.boton_generar.setProperty("primario", True)
        self.boton_generar.setMinimumHeight(34)
        self.boton_generar.clicked.connect(self.generar)
        raiz.addWidget(self.boton_generar)

        documento.suscribir(self._refrescar)
        self._refrescar()

    def _error(self, titulo, texto, padre=None):
        """Las subpestañas muestran sus errores por aquí (así las pruebas sustituyen un solo `_mostrar_error`)."""
        self._mostrar_error(titulo, texto, padre)

    @property
    def perfil(self):
        return self.sub_empresa.perfil

    def _refrescar(self):
        hay = self.documento.resultado is not None
        self.boton_generar.setEnabled(hay and not self.generando)
        self.boton_generar.setToolTip("" if hay else TEXTO_SIN_RESULTADO)
        if not self.generando and self.ultimo_pdf is None:
            self._estado(("" if hay else TEXTO_SIN_RESULTADO), "info")

    def _estado(self, texto: str, tipo: str = "info"):
        estilo.poner_caja(self.etiqueta_estado, {"ok": "cumple", "error": "nocumple", "info": "info"}[tipo])
        self.etiqueta_estado.setText(texto)
        self.etiqueta_estado.setVisible(bool(texto))

    @property
    def generando(self) -> bool:
        return self._trabajo is not None

    def opciones(self) -> memoria.OpcionesMemoria:
        return self.sub_contenido.opciones()

    # ------------------------------------------------------------------ generación
    def generar(self):
        if self.generando:
            return
        resultado = self.documento.resultado
        if resultado is None:
            self._mostrar_aviso("Memoria", TEXTO_SIN_RESULTADO, self)
            return
        proyecto = self.documento.proyecto
        nombre = proyecto.datos.get("proyecto", "").strip() or "talud"
        sugerido = "Memoria_" + "".join(c if c.isalnum() or c in "-_" else "_" for c in nombre) + ".pdf"
        ruta = self._pedir_guardar(self, "Guardar memoria de cálculo", "PDF (*.pdf)", sugerido)
        if not ruta:
            return
        if not ruta.lower().endswith(".pdf"):
            ruta += ".pdf"
        opciones = self.opciones()
        self._bloquear(True)
        self._estado("Generando la memoria: figuras, documento LaTeX y compilación...", "info")
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        QApplication.processEvents()
        try:
            from . import figuras
            figs = figuras.generar_figuras(proyecto, resultado, tempfile.mkdtemp(prefix="memoria_figuras_"), opciones)
        except (ValueError, OSError, RuntimeError) as e:
            QApplication.restoreOverrideCursor()
            self._bloquear(False)
            self._fallo(str(e))
            return
        QApplication.restoreOverrideCursor()
        t = TrabajoMemoria(proyecto, resultado, ruta, figs, opciones, self.perfil, self.carpeta_perfil)
        self._trabajo = t
        t.terminado.connect(self._al_terminar)
        t.fallo.connect(self._fallo)
        t.hilo.finished.connect(self._al_finalizar)
        t.iniciar()

    def _bloquear(self, activo: bool):
        self.subpestanas.setEnabled(not activo)
        self.boton_generar.setEnabled(not activo and self.documento.resultado is not None)
        if self.al_trabajo_cambia:
            self.al_trabajo_cambia(activo)

    def _al_terminar(self, r):
        self.ultimo_pdf = r.pdf
        if r.cumple:
            self._estado(f"Memoria generada: el talud CUMPLE.\n{r.pdf}", "ok")
        else:
            self._estado(f"Memoria generada con advertencia: el talud NO CUMPLE {len(r.fallas)} requisito(s); la "
                         f"portada y la sección de resumen lo indican.\n{r.pdf}", "error")
        self.mensaje(f"Memoria guardada: {r.pdf}")
        self._pendiente_abrir = r.pdf

    def _fallo(self, mensaje: str):
        self._estado("No se pudo generar la memoria.", "error")
        self._mostrar_error("Memoria", mensaje, self)

    def _al_finalizar(self):
        self._trabajo = None
        self._bloquear(False)
        pdf = self._pendiente_abrir
        self._pendiente_abrir = None
        if pdf and self._preguntar("Memoria", "Memoria generada.\n¿Desea abrir el PDF?", self):
            self._abrir(pdf)

    def esperar_fin(self, ms: int = 120000) -> bool:
        t = self._trabajo
        return True if t is None else t.esperar(ms)
