"""Las cuatro subpestañas de la pestaña Memoria: Empresa, Documento, Textos y adjuntos, Contenido.

- Empresa: perfil global del equipo (`perfil.json`); se guarda al instante y NO es parte del proyecto (no marca el
  proyecto como modificado ni entra en deshacer).
- Documento, Textos y adjuntos: datos del proyecto (dentro del .talud); todo cambio pasa por `documento.editar`.
- Contenido: nivel, secciones y papel de esta memoria.

Los diálogos de archivo son atributos sustituibles en las pruebas.
"""

from __future__ import annotations

import base64
import os
import tempfile

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPalette, QPen, QPixmap
from PySide6.QtWidgets import (QAbstractButton, QAbstractItemView, QCheckBox, QComboBox, QHBoxLayout, QHeaderView,
                               QLabel, QLineEdit, QListWidget, QListWidgetItem, QPlainTextEdit, QPushButton,
                               QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from .. import memoria, perfil as _perfil
from . import estilo, tema as _tema
from .qtk import mensajes

CAMPOS_EMPRESA = (("nombre", "Nombre de la empresa"), ("direccion", "Dirección"), ("telefono", "Teléfono"),
                  ("correo", "Correo"), ("web", "Sitio web"))
CAMPOS_DOCUMENTO = (("codigo", "Código del proyecto"), ("numero_memoria", "Memoria Nº"), ("revision", "Revisión"),
                    ("plano", "Plano de referencia"), ("titulo_calculista", "Título del calculista"),
                    ("registro", "Registro profesional"), ("revisor", "Revisor"))
NIVELES = (("completo", "Completo (fórmulas y sustituciones)"), ("resumido", "Resumido (solo tablas)"))
FILTRO_IMAGENES = "Imágenes (*.png *.jpg *.jpeg)"
FILTRO_LOGO = "Imágenes (*.png *.jpg *.jpeg *.svg)"
COLUMNAS_REVISION = (("rev", "Rev."), ("fecha", "Fecha"), ("elaboro", "Elaboró"), ("descripcion", "Descripción"))
AYUDA_PIE = "Variables: {empresa}, {proyecto}, {fecha} y {anio}. Déjelo vacío para no poner pie."
ANCHO_VISTA, ALTO_VISTA = 160, 80


def _pixmap_de_bytes(datos: bytes, ancho: int = ANCHO_VISTA, alto: int = ALTO_VISTA) -> QPixmap | None:
    pm = QPixmap()
    if not datos or not pm.loadFromData(datos):
        return None
    return pm.scaled(ancho, alto, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)


def _vista_previa() -> QLabel:
    """Recuadro con fondo blanco (el papel) para ver el logo o el adjunto tal como saldrá."""
    lbl = QLabel("Sin imagen")
    lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    lbl.setFixedSize(ANCHO_VISTA + 8, ALTO_VISTA + 8)
    lbl.setFrameShape(QLabel.Shape.StyledPanel)
    lbl.setAutoFillBackground(True)
    pal = lbl.palette()
    pal.setColor(QPalette.ColorRole.Window, QColor("#ffffff"))
    pal.setColor(QPalette.ColorRole.WindowText, QColor("#666666"))
    lbl.setPalette(pal)
    return lbl


def _poner_vista(lbl: QLabel, datos: bytes | None) -> None:
    pm = _pixmap_de_bytes(datos) if datos else None
    if pm is None:
        lbl.setPixmap(QPixmap())
        lbl.setText("Sin imagen")
    else:
        lbl.setPixmap(pm)


def _leer(ruta: str) -> bytes:
    with open(ruta, "rb") as f:
        return f.read()


class Muestra(QAbstractButton):
    """Cuadro de color de la paleta de acento (se pinta solo: no usa estilos en línea)."""

    def __init__(self, nombre: str, hexa: str):
        super().__init__()
        self.hexa = hexa
        self.setCheckable(True)
        self.setToolTip(f"{nombre} ({hexa})")
        self.setFixedSize(26, 26)

    def paintEvent(self, _e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setBrush(QColor(self.hexa))
        p.setPen(QPen(QColor(_tema.actual().texto if self.isChecked() else _tema.actual().borde),
                      3 if self.isChecked() else 1))
        p.drawRoundedRect(QRectF(2, 2, self.width() - 4, self.height() - 4), 4, 4)


def convertir_svg(ruta, ancho: int) -> str:
    """Rasteriza un SVG a PNG con QtSvg (la interfaz lo inyecta a `perfil.importar_logo`)."""
    from PySide6.QtGui import QImage
    from PySide6.QtSvg import QSvgRenderer
    r = QSvgRenderer(str(ruta))
    if not r.isValid():
        raise ValueError("el archivo SVG no es válido")
    tam = r.defaultSize()
    if tam.width() <= 0 or tam.height() <= 0:
        raise ValueError("el SVG no tiene tamaño")
    alto = max(1, round(ancho * tam.height() / tam.width()))
    img = QImage(ancho, alto, QImage.Format.Format_ARGB32)
    img.fill(0)
    p = QPainter(img)
    r.render(p)
    p.end()
    destino = os.path.join(tempfile.mkdtemp(prefix="logo_svg_"), "logo.png")
    img.save(destino, "PNG")
    return destino


# ============================================================================================ Empresa
class SubEmpresa(QWidget):
    """Perfil de empresa: se guarda en cada cambio, fuera del proyecto."""

    def __init__(self, carpeta_perfil, mensaje, mostrar_error):
        super().__init__()
        self.carpeta = carpeta_perfil
        self.mensaje = mensaje
        self._mostrar_error = mostrar_error
        self._pedir_logo = mensajes.abrir                   # sustituible en las pruebas
        self.perfil = _perfil.cargar(self.carpeta)
        self.campos: dict[str, QLineEdit] = {}
        self._cargando = False

        area, lay = estilo.columna_izquierda(520)
        raiz = QHBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.addWidget(area)
        raiz.addStretch(1)

        g, gl = estilo.grupo("Datos de la empresa")
        for fila, (clave, etiqueta) in enumerate(CAMPOS_EMPRESA):
            gl.addWidget(QLabel(etiqueta), fila, 0)
            e = QLineEdit()
            e.textEdited.connect(lambda texto, c=clave: self._cambiar(c, texto))
            gl.addWidget(e, fila, 1)
            self.campos[clave] = e
        gl.setColumnStretch(1, 1)
        lay.addWidget(g)

        g, gl = estilo.grupo("Logo")
        self.vista_logo = _vista_previa()
        gl.addWidget(self.vista_logo, 0, 0, 2, 1)
        self.boton_logo = QPushButton("Elegir logo...")
        self.boton_logo.clicked.connect(self.elegir_logo)
        self.boton_quitar_logo = QPushButton("Quitar")
        self.boton_quitar_logo.clicked.connect(self.quitar_logo)
        gl.addWidget(self.boton_logo, 0, 1)
        gl.addWidget(self.boton_quitar_logo, 1, 1)
        gl.addWidget(estilo.nota("PNG, JPG o SVG, de al menos 100 x 100 px y hasta 8 MB. Sin logo, la memoria lleva "
                                 "el nombre de la empresa en texto."), 2, 0, 1, 2)
        gl.setColumnStretch(1, 1)
        lay.addWidget(g)

        g, gl = estilo.grupo("Color de acento")
        self.muestras: list[Muestra] = []
        fila_m = QHBoxLayout()
        for nombre, hexa in _perfil.PALETA_ACENTO:
            m = Muestra(nombre, hexa)
            m.clicked.connect(lambda _c=False, h=hexa: self._poner_color(h))
            fila_m.addWidget(m)
            self.muestras.append(m)
        fila_m.addStretch(1)
        gl.addLayout(fila_m, 0, 0, 1, 2)
        gl.addWidget(QLabel("Color (#RRGGBB)"), 1, 0)
        self.campo_color = QLineEdit()
        self.campo_color.setMaximumWidth(110)
        self.campo_color.textEdited.connect(self._color_escrito)
        gl.addWidget(self.campo_color, 1, 1)
        self.estado_color = QLabel("")
        self.estado_color.setWordWrap(True)
        gl.addWidget(self.estado_color, 2, 0, 1, 2)
        lay.addWidget(g)

        g, gl = estilo.grupo("Pie de página y papel")
        gl.addWidget(QLabel("Pie de página"), 0, 0)
        self.campo_pie = QLineEdit()
        self.campo_pie.textEdited.connect(lambda t: self._cambiar("pie", t))
        gl.addWidget(self.campo_pie, 0, 1)
        gl.addWidget(estilo.nota(AYUDA_PIE), 1, 0, 1, 2)
        self.casilla_zeroslope = QCheckBox("Poner «Calculado con ZeroSlope» en el pie")
        self.casilla_zeroslope.toggled.connect(lambda v: self._cambiar("mostrar_zeroslope", v))
        gl.addWidget(self.casilla_zeroslope, 2, 0, 1, 2)
        gl.addWidget(QLabel("Papel"), 3, 0)
        self.combo_papel = QComboBox()
        for papel in _perfil.PAPELES:
            self.combo_papel.addItem(papel, papel)
        self.combo_papel.currentIndexChanged.connect(lambda _i: self._cambiar("papel", self.combo_papel.currentData()))
        gl.addWidget(self.combo_papel, 3, 1)
        gl.setColumnStretch(1, 1)
        lay.addWidget(g)
        lay.addWidget(estilo.nota("El perfil es de este equipo: vale para todos los proyectos y se guarda al instante."))
        lay.addStretch(1)
        self.cargar()

    # ---- estado <-> controles
    def cargar(self) -> None:
        """Vuelca el perfil guardado en los controles (sin escribir nada)."""
        self._cargando = True
        try:
            self.perfil = _perfil.cargar(self.carpeta)
            for clave, e in self.campos.items():
                e.setText(getattr(self.perfil, clave))
            self.campo_pie.setText(self.perfil.pie)
            self.casilla_zeroslope.setChecked(self.perfil.mostrar_zeroslope)
            self.combo_papel.setCurrentIndex(self.combo_papel.findData(self.perfil.papel))
            self._mostrar_color(self.perfil.color_acento)
            self._refrescar_logo()
        finally:
            self._cargando = False

    def _guardar(self) -> None:
        try:
            _perfil.guardar(self.perfil, self.carpeta)
        except OSError as e:
            self._mostrar_error("Perfil de empresa", f"No se pudo guardar el perfil: {e}", self)

    def _cambiar(self, clave: str, valor) -> None:
        if self._cargando or getattr(self.perfil, clave) == valor:
            return
        setattr(self.perfil, clave, valor)
        self._guardar()

    # ---- color
    def _mostrar_color(self, hexa: str) -> None:
        if self.campo_color.text().upper() != hexa:
            self.campo_color.setText(hexa)
        for m in self.muestras:
            m.setChecked(m.hexa == hexa)
        self.estado_color.setVisible(False)

    def _poner_color(self, texto: str) -> bool:
        try:
            hexa = _perfil.validar_color(texto)
        except ValueError as e:
            estilo.poner_caja(self.estado_color, "nocumple")
            self.estado_color.setText(str(e))
            self.estado_color.setVisible(True)
            self.mensaje(str(e))
            return False
        self.estado_color.setVisible(False)
        for m in self.muestras:
            m.setChecked(m.hexa == hexa)
        self._cambiar("color_acento", hexa)
        return True

    def _color_escrito(self, texto: str) -> None:
        if len(texto.strip()) >= 7 or not texto.strip():
            self._poner_color(texto)
        else:
            self.estado_color.setVisible(False)

    # ---- logo
    def _refrescar_logo(self) -> None:
        ruta = _perfil.ruta_logo(self.carpeta)
        _poner_vista(self.vista_logo, _leer(str(ruta)) if ruta else None)
        self.boton_quitar_logo.setEnabled(ruta is not None)

    def elegir_logo(self) -> None:
        origen = self._pedir_logo(self, "Elegir el logo de la empresa", FILTRO_LOGO)
        if not origen:
            return
        try:
            _perfil.importar_logo(origen, self.carpeta, convertir_svg=convertir_svg)
        except ValueError as e:
            self._mostrar_error("Logo de la empresa", str(e), self)
            return
        self._refrescar_logo()
        self.mensaje("Logo de la empresa guardado en el perfil.")

    def quitar_logo(self) -> None:
        _perfil.quitar_logo(self.carpeta)
        self._refrescar_logo()


# ============================================================================================ Documento
class SubDocumento(QWidget):
    """Datos del documento, logo del cliente y tabla de revisiones (dentro del proyecto)."""

    def __init__(self, documento, mostrar_error):
        super().__init__()
        self.documento = documento
        self._mostrar_error = mostrar_error
        self._pedir_imagen = mensajes.abrir
        self._refrescando = False
        self.campos: dict[str, QLineEdit] = {}

        area, lay = estilo.columna_izquierda(560)
        raiz = QHBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.addWidget(area)
        derecha = QWidget()
        derecha.setMaximumWidth(820)
        lay_der = QVBoxLayout(derecha)
        raiz.addWidget(derecha, 1)
        raiz.addStretch(0)

        g, gl = estilo.grupo("Documento")
        for fila, (clave, etiqueta) in enumerate(CAMPOS_DOCUMENTO):
            gl.addWidget(QLabel(etiqueta), fila, 0)
            e = QLineEdit()
            e.textEdited.connect(lambda texto, c=clave: self._editar_dato(c, texto))
            gl.addWidget(e, fila, 1)
            self.campos[clave] = e
        gl.setColumnStretch(1, 1)
        lay.addWidget(g)

        g, gl = estilo.grupo("Logo del cliente")
        self.vista_cliente = _vista_previa()
        gl.addWidget(self.vista_cliente, 0, 0, 2, 1)
        self.boton_logo_cliente = QPushButton("Elegir logo...")
        self.boton_logo_cliente.clicked.connect(self.elegir_logo_cliente)
        self.boton_quitar_cliente = QPushButton("Quitar")
        self.boton_quitar_cliente.clicked.connect(self.quitar_logo_cliente)
        gl.addWidget(self.boton_logo_cliente, 0, 1)
        gl.addWidget(self.boton_quitar_cliente, 1, 1)
        gl.addWidget(estilo.nota("Va arriba a la derecha de la portada; se guarda dentro del proyecto."), 2, 0, 1, 2)
        gl.setColumnStretch(1, 1)
        lay.addWidget(g)

        g, gl = estilo.grupo("Revisiones")
        self.tabla = QTableWidget(0, len(COLUMNAS_REVISION))
        self.tabla.setHorizontalHeaderLabels([t for _, t in COLUMNAS_REVISION])
        self.tabla.verticalHeader().setVisible(False)
        cabecera = self.tabla.horizontalHeader()
        cabecera.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        cabecera.setSectionResizeMode(len(COLUMNAS_REVISION) - 1, QHeaderView.ResizeMode.Stretch)
        self.tabla.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tabla.setMinimumHeight(170)
        self.tabla.itemChanged.connect(self._revision_editada)
        gl.addWidget(self.tabla, 0, 0, 1, 2)
        self.boton_agregar_rev = QPushButton("Agregar revisión")
        self.boton_agregar_rev.clicked.connect(self.agregar_revision)
        self.boton_borrar_rev = QPushButton("Borrar revisión")
        self.boton_borrar_rev.clicked.connect(self.borrar_revision)
        gl.addWidget(self.boton_agregar_rev, 1, 0)
        gl.addWidget(self.boton_borrar_rev, 1, 1)
        gl.addWidget(estilo.nota(f"Hasta {memoria_max()} filas. Con la tabla vacía, la portada lleva una sola fila: "
                                 "emisión para revisión."), 2, 0, 1, 2)
        lay.addStretch(1)
        lay_der.addWidget(g)
        lay_der.addStretch(1)
        documento.suscribir(self.refrescar)
        self.refrescar()

    # ---- datos
    def _editar_dato(self, clave: str, texto: str) -> None:
        if self._refrescando or self.documento.proyecto.datos.get(clave) == texto:
            return
        self.documento.editar(f"Editar {clave}", lambda p: p.poner_dato(clave, texto), fusionar=True)

    def _editar(self, descripcion: str, fn, fusionar: bool = False) -> bool:
        try:
            self.documento.editar(descripcion, fn, fusionar=fusionar)
        except ValueError as e:
            self._mostrar_error("Memoria", str(e), self)
            return False
        return True

    # ---- logo del cliente
    def elegir_logo_cliente(self) -> None:
        origen = self._pedir_imagen(self, "Elegir el logo del cliente", FILTRO_IMAGENES)
        if not origen:
            return
        try:
            datos = _leer(origen)
        except OSError as e:
            self._mostrar_error("Logo del cliente", f"No se pudo leer el archivo: {e}", self)
            return
        self._editar("Logo del cliente", lambda p: p.poner_logo_cliente(datos))

    def quitar_logo_cliente(self) -> None:
        self._editar("Quitar logo del cliente", lambda p: p.poner_logo_cliente(None))

    # ---- revisiones
    def _filas(self) -> list[dict]:
        out = []
        for r in range(self.tabla.rowCount()):
            fila = {}
            for c, (clave, _) in enumerate(COLUMNAS_REVISION):
                it = self.tabla.item(r, c)
                fila[clave] = it.text() if it else ""
            out.append(fila)
        return out

    def _revision_editada(self, _item) -> None:
        if self._refrescando:
            return
        filas = self._filas()
        if filas != self.documento.proyecto.memoria["revisiones"]:
            if not self._editar("Editar revisiones", lambda p: p.poner_revisiones(filas), fusionar=True):
                self.refrescar()

    def agregar_revision(self) -> None:
        actuales = self.documento.proyecto.memoria["revisiones"]
        nueva = {"rev": str(len(actuales)), "fecha": "", "elaboro": "", "descripcion": ""}
        self._editar("Agregar revisión", lambda p: p.poner_revisiones([*actuales, nueva]))

    def borrar_revision(self) -> None:
        fila = self.tabla.currentRow()
        actuales = list(self.documento.proyecto.memoria["revisiones"])
        if 0 <= fila < len(actuales):
            del actuales[fila]
            self._editar("Borrar revisión", lambda p: p.poner_revisiones(actuales))

    # ---- refresco
    def refrescar(self) -> None:
        self._refrescando = True
        try:
            p = self.documento.proyecto
            for clave, e in self.campos.items():
                if e.text() != p.datos.get(clave, ""):
                    e.setText(p.datos.get(clave, ""))
            logo = p.memoria["logo_cliente"]
            _poner_vista(self.vista_cliente, base64.b64decode(logo["datos"]) if logo else None)
            self.boton_quitar_cliente.setEnabled(logo is not None)
            filas = p.memoria["revisiones"]
            if filas != self._filas():
                self.tabla.setRowCount(len(filas))
                for r, f in enumerate(filas):
                    for c, (clave, _) in enumerate(COLUMNAS_REVISION):
                        self.tabla.setItem(r, c, QTableWidgetItem(f[clave]))
        finally:
            self._refrescando = False


def memoria_max() -> int:
    from ..proyecto import MAX_REVISIONES
    return MAX_REVISIONES


# ============================================================================================ Textos y adjuntos
class SubTextos(QWidget):
    """Texto de «Objeto y alcance», observaciones del profesional y adjuntos."""

    def __init__(self, documento, mostrar_error):
        super().__init__()
        self.documento = documento
        self._mostrar_error = mostrar_error
        self._pedir_imagen = mensajes.abrir
        self._refrescando = False

        raiz = QHBoxLayout(self)
        raiz.setContentsMargins(6, 6, 6, 6)
        izq = QWidget()
        il = QVBoxLayout(izq)
        il.setContentsMargins(0, 0, 0, 0)

        g, gl = estilo.grupo("Objeto y alcance")
        self.texto_alcance = QPlainTextEdit()
        self.texto_alcance.setMinimumHeight(120)
        self.texto_alcance.textChanged.connect(self._alcance_editado)
        gl.addWidget(self.texto_alcance, 0, 0, 1, 2)
        self.boton_restaurar = QPushButton("Restaurar texto base")
        self.boton_restaurar.clicked.connect(self.restaurar_alcance)
        gl.addWidget(self.boton_restaurar, 1, 0)
        gl.addWidget(estilo.nota("Una línea en blanco separa párrafos; las líneas que empiezan con «- » forman una "
                                 "lista."), 1, 1)
        gl.setColumnStretch(1, 1)
        il.addWidget(g)

        g, gl = estilo.grupo("Observaciones y conclusiones del profesional")
        self.texto_observaciones = QPlainTextEdit()
        self.texto_observaciones.setMinimumHeight(110)
        self.texto_observaciones.textChanged.connect(self._observaciones_editadas)
        gl.addWidget(self.texto_observaciones, 0, 0)
        il.addWidget(g, 1)
        raiz.addWidget(izq, 3)

        der = QWidget()
        dl = QVBoxLayout(der)
        dl.setContentsMargins(0, 0, 0, 0)
        g, gl = estilo.grupo("Adjuntos (anexo de la memoria)")
        self.lista = QListWidget()
        self.lista.setEditTriggers(QAbstractItemView.EditTrigger.DoubleClicked | QAbstractItemView.EditTrigger.EditKeyPressed)
        self.lista.currentRowChanged.connect(self._vista_adjunto)
        self.lista.itemChanged.connect(self._titulo_editado)
        gl.addWidget(self.lista, 0, 0, 1, 4)
        self.boton_agregar = QPushButton("Agregar imagen...")
        self.boton_agregar.clicked.connect(self.agregar_adjunto)
        self.boton_subir = QPushButton("Subir")
        self.boton_subir.clicked.connect(lambda: self.mover(-1))
        self.boton_bajar = QPushButton("Bajar")
        self.boton_bajar.clicked.connect(lambda: self.mover(1))
        self.boton_quitar = QPushButton("Quitar")
        self.boton_quitar.clicked.connect(self.quitar)
        gl.addWidget(self.boton_agregar, 1, 0)
        gl.addWidget(self.boton_subir, 1, 1)
        gl.addWidget(self.boton_bajar, 1, 2)
        gl.addWidget(self.boton_quitar, 1, 3)
        self.vista = _vista_previa()
        self.vista.setFixedSize(2 * ANCHO_VISTA + 8, 2 * ALTO_VISTA + 8)
        gl.addWidget(self.vista, 2, 0, 1, 4, Qt.AlignmentFlag.AlignHCenter)
        gl.addWidget(estilo.nota("Doble clic en un título para cambiarlo. Salen al final como Figura A1, A2..."), 3, 0, 1, 4)
        dl.addWidget(g)
        dl.addStretch(1)
        raiz.addWidget(der, 2)

        documento.suscribir(self.refrescar)
        self.refrescar()

    def _editar(self, descripcion: str, fn, fusionar: bool = False) -> bool:
        try:
            self.documento.editar(descripcion, fn, fusionar=fusionar)
        except ValueError as e:
            self._mostrar_error("Memoria", str(e), self)
            return False
        return True

    # ---- alcance
    def _texto_base(self) -> str:
        return memoria.alcance_base(self.documento.proyecto, self.documento.resultado)

    def _alcance_editado(self) -> None:
        if self._refrescando:
            return
        texto = self.texto_alcance.toPlainText()
        actual = self.documento.proyecto.memoria["alcance"]
        if actual is None and texto == self._texto_base():
            return                                    # sigue siendo el texto base: no se guarda nada
        if texto != actual:
            self._editar("Editar alcance", lambda p: p.poner_memoria_texto("alcance", texto), fusionar=True)

    def restaurar_alcance(self) -> None:
        self._editar("Restaurar texto base", lambda p: p.poner_memoria_texto("alcance", None))

    def _observaciones_editadas(self) -> None:
        if self._refrescando:
            return
        texto = self.texto_observaciones.toPlainText()
        if texto != self.documento.proyecto.memoria["observaciones"]:
            self._editar("Editar observaciones", lambda p: p.poner_memoria_texto("observaciones", texto), fusionar=True)

    # ---- adjuntos
    def agregar_adjunto(self) -> None:
        origen = self._pedir_imagen(self, "Agregar una imagen adjunta", FILTRO_IMAGENES)
        if not origen:
            return
        try:
            datos = _leer(origen)
        except OSError as e:
            self._mostrar_error("Adjunto", f"No se pudo leer el archivo: {e}", self)
            return
        titulo = os.path.splitext(os.path.basename(origen))[0]
        if self._editar("Agregar adjunto", lambda p: p.agregar_adjunto(datos, titulo)):
            self.lista.setCurrentRow(self.lista.count() - 1)

    def _titulo_editado(self, item: QListWidgetItem) -> None:
        if self._refrescando:
            return
        i = self.lista.row(item)
        titulo = item.text()
        if 0 <= i < len(self.documento.proyecto.memoria["adjuntos"]):
            if titulo != self.documento.proyecto.memoria["adjuntos"][i]["titulo"]:
                self._editar("Renombrar adjunto", lambda p: p.poner_titulo_adjunto(i, titulo), fusionar=True)

    def mover(self, paso: int) -> None:
        i = self.lista.currentRow()
        n = self.lista.count()
        if 0 <= i < n and 0 <= i + paso < n:
            if self._editar("Mover adjunto", lambda p: p.mover_adjunto(i, paso)):
                self.lista.setCurrentRow(i + paso)

    def quitar(self) -> None:
        i = self.lista.currentRow()
        if i >= 0:
            self._editar("Quitar adjunto", lambda p: p.borrar_adjunto(i))

    def _vista_adjunto(self, i: int) -> None:
        adj = self.documento.proyecto.memoria["adjuntos"]
        if 0 <= i < len(adj):
            pm = _pixmap_de_bytes(base64.b64decode(adj[i]["datos"]), 2 * ANCHO_VISTA, 2 * ALTO_VISTA)
            if pm is not None:
                self.vista.setPixmap(pm)
                return
        self.vista.setPixmap(QPixmap())
        self.vista.setText("Sin imagen")

    # ---- refresco
    def refrescar(self) -> None:
        self._refrescando = True
        try:
            m = self.documento.proyecto.memoria
            alcance = self._texto_base() if m["alcance"] is None else m["alcance"]
            if self.texto_alcance.toPlainText() != alcance:
                self.texto_alcance.setPlainText(alcance)
            self.boton_restaurar.setEnabled(m["alcance"] is not None)
            if self.texto_observaciones.toPlainText() != m["observaciones"]:
                self.texto_observaciones.setPlainText(m["observaciones"])
            titulos = [a["titulo"] for a in m["adjuntos"]]
            actual = self.lista.currentRow()
            if titulos != [self.lista.item(k).text() for k in range(self.lista.count())]:
                self.lista.clear()
                for t in titulos:
                    it = QListWidgetItem(t)
                    it.setFlags(it.flags() | Qt.ItemFlag.ItemIsEditable)
                    self.lista.addItem(it)
                if titulos:
                    self.lista.setCurrentRow(min(max(actual, 0), len(titulos) - 1))
            self._vista_adjunto(self.lista.currentRow())
            hay = bool(titulos)
            for b in (self.boton_subir, self.boton_bajar, self.boton_quitar):
                b.setEnabled(hay)
        finally:
            self._refrescando = False


# ============================================================================================ Contenido
class SubContenido(QWidget):
    """Qué lleva esta memoria: nivel, secciones y papel."""

    INDICE = (
        ("Portada", "Logo de la empresa y del cliente, datos del proyecto, firmas y tabla de revisiones."),
        ("Índice, lista de figuras y de tablas", "Opcional."),
        ("1. Información general", "Objeto y alcance, norma, unidades, metodología y criterios del programa."),
        ("2. Datos de diseño", "Geometría, estratos, materiales y cargas, con la figura del modelo."),
        ("3. Sismo y criterios de la norma", "Datos, procedimiento de kh, kv y FS mínimos con sus citas."),
        ("4. Análisis", "Grilla de centros, tangencias, opciones y círculos evaluados."),
        ("5. Resultados", "Círculo crítico, FS y verificación por condición y método, mapas y avisos."),
        ("6. Limitaciones y responsabilidad del profesional", "Opcional."),
        ("7. Resumen y conclusiones", "Estado CUMPLE / NO CUMPLE, tabla resumen y observaciones del profesional."),
        ("Anexos", "Notación, referencias, documentos adjuntos y tablas de dovelas (nivel completo)."),
    )

    def __init__(self):
        super().__init__()
        raiz = QHBoxLayout(self)
        raiz.setContentsMargins(6, 6, 6, 6)
        area, lay = estilo.columna_izquierda(430)
        raiz.addWidget(area)
        g, gl = estilo.grupo("Contenido")
        gl.addWidget(QLabel("Nivel de detalle"), 0, 0)
        self.combo_nivel = QComboBox()
        for clave, texto in NIVELES:
            self.combo_nivel.addItem(texto, clave)
        gl.addWidget(self.combo_nivel, 0, 1)
        self.casilla_mapa = QCheckBox("Incluir el mapa de FS (solo en modo búsqueda)")
        self.casilla_dovelas = QCheckBox("Incluir la tabla de dovelas")
        self.casilla_listas = QCheckBox("Incluir la lista de figuras y de tablas")
        self.casilla_limitaciones = QCheckBox("Incluir limitaciones y responsabilidad del profesional")
        self.casilla_adjuntos = QCheckBox("Incluir los documentos adjuntos")
        for fila, c in enumerate((self.casilla_mapa, self.casilla_dovelas, self.casilla_listas,
                                  self.casilla_limitaciones, self.casilla_adjuntos), start=1):
            c.setChecked(True)
            gl.addWidget(c, fila, 0, 1, 2)
        gl.addWidget(QLabel("Papel de esta memoria"), 6, 0)
        self.combo_papel = QComboBox()
        self.combo_papel.addItem("El del perfil de empresa", None)
        for papel in _perfil.PAPELES:
            self.combo_papel.addItem(papel, papel)
        gl.addWidget(self.combo_papel, 6, 1)
        gl.setColumnStretch(1, 1)
        lay.addWidget(g)
        lay.addStretch(1)

        der = QWidget()
        dl = QVBoxLayout(der)
        dl.setContentsMargins(8, 4, 8, 4)
        titulo = QLabel("Memoria de cálculo en PDF")
        titulo.setProperty("titulo", "true")
        dl.addWidget(titulo)
        g, gl = estilo.grupo("Contenido de la memoria")
        self.indice = QLabel("")
        self.indice.setTextFormat(Qt.TextFormat.RichText)
        self.indice.setWordWrap(True)
        gl.addWidget(self.indice, 0, 0)
        dl.addWidget(g)
        dl.addWidget(estilo.nota("Junto al PDF queda la carpeta <nombre>_archivos con el archivo .tex, las figuras y "
                                 "las imágenes, por si desea editarlo."))
        dl.addStretch(1)
        raiz.addWidget(der, 1)
        self._pintar_indice()
        _tema.suscribir(self._pintar_indice)

    def _pintar_indice(self) -> None:
        gris = _tema.actual().atenuado
        html = "".join(f"<p style='margin:0 0 6px 0'><b>{t}</b><br><span style='color:{gris}'>{d}</span></p>"
                       for t, d in self.INDICE)
        self.indice.setText(estilo.subindices(html))

    def opciones(self) -> memoria.OpcionesMemoria:
        return memoria.OpcionesMemoria(
            self.combo_nivel.currentData(), self.casilla_mapa.isChecked(), self.casilla_dovelas.isChecked(),
            papel=self.combo_papel.currentData(), incluir_listas=self.casilla_listas.isChecked(),
            incluir_limitaciones=self.casilla_limitaciones.isChecked(),
            incluir_adjuntos=self.casilla_adjuntos.isChecked())
