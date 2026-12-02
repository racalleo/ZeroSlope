"""Pestaña Memoria: datos del documento, contenido y generación de la memoria de cálculo en PDF.

Las figuras se generan en el hilo de la interfaz (son widgets) y la compilación LaTeX corre en un hilo aparte que
nunca toca widgets: solo emite señales (mismo patrón que `trabajo.py`).
"""

from __future__ import annotations

import os
import tempfile

from PySide6.QtCore import QObject, Qt, QThread, Signal
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QHBoxLayout, QLabel, QLineEdit, QPushButton,
                               QVBoxLayout, QWidget)

from .. import memoria
from . import estilo
from .qtk import mensajes

CAMPOS = (("codigo", "Código del proyecto"), ("numero_memoria", "Memoria Nº"), ("revision", "Revisión"),
          ("plano", "Plano de referencia"), ("titulo_calculista", "Título del calculista"),
          ("registro", "Registro profesional"), ("revisor", "Revisor"))
NIVELES = (("completo", "Completo (fórmulas y sustituciones)"), ("resumido", "Resumido (solo tablas)"))
TEXTO_SIN_RESULTADO = "Calcule primero en la pestaña Análisis."
INDICE = (
    ("Portada", "Logo, datos del proyecto, responsables y revisiones."),
    ("1. Información general", "Objeto y alcance, norma, unidades, metodología con fórmulas y criterios del programa."),
    ("2. Datos de diseño", "Geometría, estratos, materiales y cargas, con la figura del modelo."),
    ("3. Sismo y criterios de la norma", "Datos, procedimiento paso a paso de kh, kv y FS mínimos con sus citas."),
    ("4. Análisis", "Grilla de centros, tangencias, opciones y círculos evaluados."),
    ("5. Resultados", "Círculo crítico, FS y verificación por condición y método, dovelas, mapas y avisos."),
    ("6. Resumen y conclusiones", "Estado CUMPLE / NO CUMPLE, tabla resumen, observaciones y firmas."),
    ("Anexos", "Notación y referencias."),
)


class TrabajoMemoria(QObject):
    """Compila la memoria en un hilo. El hilo no toca widgets: emite `terminado` o `fallo`."""

    terminado = Signal(object)         # ResultadoMemoria
    fallo = Signal(str)                # mensaje en español

    def __init__(self, proyecto, resultado, ruta_pdf: str, figs: dict, opciones):
        super().__init__()
        self._args = (proyecto.copia(), resultado, ruta_pdf, figs, opciones)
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
            r = memoria.generar(*self._args)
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
    def __init__(self, documento, mensaje):
        super().__init__()
        self.documento = documento
        self.mensaje = mensaje
        self.al_trabajo_cambia = None                 # (bool) al empezar y terminar la generación
        # Se pueden sustituir (en las pruebas) para no abrir diálogos reales
        self._pedir_guardar = mensajes.guardar
        self._preguntar = mensajes.askyesno
        self._mostrar_error = mensajes.showerror
        self._mostrar_aviso = mensajes.showwarning
        self._abrir = lambda ruta: os.startfile(ruta)       # noqa: S606 (Windows)
        self._trabajo: TrabajoMemoria | None = None
        self._refrescando = False
        self.ultimo_pdf: str | None = None
        self._pendiente_abrir: str | None = None
        self.campos: dict[str, QLineEdit] = {}

        raiz = QHBoxLayout(self)
        raiz.setContentsMargins(6, 6, 6, 6)
        izq, lay = estilo.columna_izquierda(400)
        self.panel_datos = izq

        g, gl = estilo.grupo("Documento")
        for fila, (clave, etiqueta) in enumerate(CAMPOS):
            gl.addWidget(QLabel(etiqueta), fila, 0)
            e = QLineEdit()
            e.textEdited.connect(lambda texto, c=clave: self._editar_dato(c, texto))
            gl.addWidget(e, fila, 1)
            self.campos[clave] = e
        gl.setColumnStretch(1, 1)
        lay.addWidget(g)

        g, gl = estilo.grupo("Contenido")
        gl.addWidget(QLabel("Nivel de detalle"), 0, 0)
        self.combo_nivel = QComboBox()
        for clave, texto in NIVELES:
            self.combo_nivel.addItem(texto, clave)
        gl.addWidget(self.combo_nivel, 0, 1)
        self.casilla_mapa = QCheckBox("Incluir el mapa de FS (solo en modo búsqueda)")
        self.casilla_mapa.setChecked(True)
        gl.addWidget(self.casilla_mapa, 1, 0, 1, 2)
        self.casilla_dovelas = QCheckBox("Incluir la tabla de dovelas")
        self.casilla_dovelas.setChecked(True)
        gl.addWidget(self.casilla_dovelas, 2, 0, 1, 2)
        gl.setColumnStretch(1, 1)
        lay.addWidget(g)
        lay.addStretch(1)

        self.boton_generar = QPushButton("Generar memoria")
        self.boton_generar.setProperty("primario", True)
        self.boton_generar.setMinimumHeight(34)
        self.boton_generar.clicked.connect(self.generar)
        acciones = QWidget()
        al = QVBoxLayout(acciones)
        al.setContentsMargins(8, 4, 10, 0)
        al.addWidget(self.boton_generar)
        col = QWidget()
        col.setFixedWidth(400)
        cl = QVBoxLayout(col)
        cl.setContentsMargins(0, 0, 0, 0)
        cl.addWidget(izq, 1)
        cl.addWidget(acciones)
        raiz.addWidget(col)

        der = QWidget()
        dl = QVBoxLayout(der)
        dl.setContentsMargins(8, 4, 8, 4)
        titulo = QLabel("Memoria de cálculo en PDF")
        titulo.setStyleSheet("color:#111111; font-weight:600; font-size:12pt;")
        dl.addWidget(titulo)
        self.etiqueta_estado = QLabel("")
        self.etiqueta_estado.setWordWrap(True)
        dl.addWidget(self.etiqueta_estado)
        g, gl = estilo.grupo("Contenido de la memoria")
        html = "".join(f"<p style='margin:0 0 6px 0'><b>{t}</b><br><span style='color:#6b6b6b'>{d}</span></p>"
                       for t, d in INDICE)
        indice = QLabel(estilo.subindices(html))
        indice.setTextFormat(Qt.TextFormat.RichText)
        indice.setWordWrap(True)
        gl.addWidget(indice, 0, 0)
        dl.addWidget(g)
        dl.addWidget(estilo.nota("Junto al PDF queda la carpeta <nombre>_archivos con el archivo .tex y las figuras, "
                                 "por si desea editarlo."))
        dl.addStretch(1)
        raiz.addWidget(der, 1)

        documento.suscribir(self._refrescar)
        self._refrescar()

    # ------------------------------------------------------------------ datos
    def _editar_dato(self, clave: str, texto: str):
        if self._refrescando or self.documento.proyecto.datos.get(clave) == texto:
            return
        self.documento.editar(f"Editar {clave}", lambda p: p.poner_dato(clave, texto), fusionar=True)

    def _refrescar(self):
        self._refrescando = True
        try:
            datos = self.documento.proyecto.datos
            for clave, e in self.campos.items():
                if e.text() != datos.get(clave, ""):
                    e.setText(datos.get(clave, ""))
        finally:
            self._refrescando = False
        hay = self.documento.resultado is not None
        self.boton_generar.setEnabled(hay and not self.generando)
        self.boton_generar.setToolTip("" if hay else TEXTO_SIN_RESULTADO)
        if not self.generando and self.ultimo_pdf is None:
            self._estado(("" if hay else TEXTO_SIN_RESULTADO), "info")

    def _estado(self, texto: str, tipo: str = "info"):
        estilos = {"ok": "background:#e9f7ef; color:#145a32; border:1px solid #b6e3c8;",
                   "error": "background:#fdecea; color:#922b21; border:1px solid #e6a9a1;",
                   "info": "background:#f4f4f4; color:#444444; border:1px solid #dddddd;"}
        self.etiqueta_estado.setStyleSheet(estilos[tipo] + " border-radius:6px; padding:6px 8px;")
        self.etiqueta_estado.setText(texto)
        self.etiqueta_estado.setVisible(bool(texto))

    @property
    def generando(self) -> bool:
        return self._trabajo is not None

    def opciones(self) -> memoria.OpcionesMemoria:
        return memoria.OpcionesMemoria(self.combo_nivel.currentData(), self.casilla_mapa.isChecked(),
                                       self.casilla_dovelas.isChecked())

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
        t = TrabajoMemoria(proyecto, resultado, ruta, figs, opciones)
        self._trabajo = t
        t.terminado.connect(self._al_terminar)
        t.fallo.connect(self._fallo)
        t.hilo.finished.connect(self._al_finalizar)
        t.iniciar()

    def _bloquear(self, activo: bool):
        self.panel_datos.setEnabled(not activo)
        self.boton_generar.setEnabled(not activo and self.documento.resultado is not None)
        if self.al_trabajo_cambia:
            self.al_trabajo_cambia(activo)

    def _al_terminar(self, r):
        self.ultimo_pdf = r.pdf
        if r.cumple:
            self._estado(f"Memoria generada: el talud CUMPLE.\n{r.pdf}", "ok")
        else:
            self._estado(f"Memoria generada con advertencia: el talud NO CUMPLE {len(r.fallas)} requisito(s); la "
                         f"portada y la sección 6 lo indican.\n{r.pdf}", "error")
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
