"""Pestaña Sismo: datos de la norma, componente vertical, coeficiente kh paso a paso y FS mínimos con su cita."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (QComboBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QVBoxLayout, QWidget)

from .. import calculo
from ..formato import a_numero, kh_texto, num, num_corto
from ..motor.normas import NORMAS
from ..motor.normas.nsr10 import MATERIALES as MINIMO_RELACION_NSR10
from . import estilo
from .tablas import crear_tabla, poner_celda

ROJO_SUAVE = "background:#fdecea; color:#922b21; border:1px solid #e6a9a1; border-radius:6px; padding:6px 8px;"
CONDICIONES = {"Permanente": "permanente", "Temporal": "temporal"}
COLUMNAS_PASOS = ("Descripción", "Fórmula", "Valor", "Referencia")


def _cita_texto(cita) -> str:
    return "dato del usuario" if cita is None else f"{cita.norma}, {cita.referencia}"


def _etiqueta_error() -> QLabel:
    e = QLabel("")
    e.setWordWrap(True)
    e.setStyleSheet(ROJO_SUAVE)
    e.hide()
    return e


class PestanaSismo(QWidget):
    def __init__(self, documento, mensaje):
        super().__init__()
        self.documento = documento
        self.mensaje = mensaje
        self._refrescando = False
        self._norma_construida: str | None = None
        self._rechazados: dict[str, str] = {}              # clave -> texto rechazado que el usuario aún ve
        self.entradas: dict[str, QWidget] = {}             # clave del campo -> QComboBox o QLineEdit
        self.notas_campo: dict[str, QLabel] = {}

        raiz = QHBoxLayout(self)
        raiz.setContentsMargins(6, 6, 6, 6)
        izq, lay = estilo.columna_izquierda(430)
        raiz.addWidget(izq)

        g, gl = estilo.grupo("Norma y condición")
        gl.addWidget(QLabel("Norma"), 0, 0)
        self.combo_norma = QComboBox()
        self.combo_norma.addItems(list(NORMAS))
        self.combo_norma.activated.connect(self._norma_elegida)
        gl.addWidget(self.combo_norma, 0, 1)
        gl.addWidget(QLabel("Condición"), 1, 0)
        self.combo_condicion = QComboBox()
        for texto, clave in CONDICIONES.items():
            self.combo_condicion.addItem(texto, clave)
        self.combo_condicion.activated.connect(self._condicion_elegida)
        gl.addWidget(self.combo_condicion, 1, 1)
        self.etiqueta_norma = QLabel("")
        self.etiqueta_norma.setWordWrap(True)
        gl.addWidget(self.etiqueta_norma, 2, 0, 1, 2)
        gl.setColumnStretch(1, 1)
        lay.addWidget(g)

        self.grupo_datos, self.lay_datos = estilo.grupo("Datos de la norma")
        lay.addWidget(self.grupo_datos)
        self.error_edicion = _etiqueta_error()
        lay.addWidget(self.error_edicion)

        g, gl = estilo.grupo("Componente vertical")
        gl.addWidget(estilo.etiqueta("k<sub>v</sub>"), 0, 0)
        self.campo_kv = QLineEdit()
        self.campo_kv.setPlaceholderText("0")
        self.campo_kv.setFixedWidth(80)
        self.campo_kv.textEdited.connect(self._kv_editado)
        gl.addWidget(self.campo_kv, 0, 1)
        gl.setColumnStretch(2, 1)
        lay.addWidget(g)
        lay.addStretch(1)

        der = QWidget()
        dl = QVBoxLayout(der)
        dl.setContentsMargins(0, 2, 0, 0)
        dl.setSpacing(6)
        raiz.addWidget(der, 1)

        g, gl = estilo.grupo("Coeficiente sísmico")
        self.etiqueta_kh = QLabel("")
        f = QFont("Segoe UI", 24)
        f.setBold(True)
        self.etiqueta_kh.setFont(f)
        self.etiqueta_kh.setTextFormat(Qt.TextFormat.RichText)
        self.etiqueta_kh.setStyleSheet("color:#000000;")
        gl.addWidget(self.etiqueta_kh, 0, 0)
        self.nota_kh = estilo.nota("")
        gl.addWidget(self.nota_kh, 1, 0)
        self.tabla_pasos = crear_tabla(COLUMNAS_PASOS, 60)
        self.tabla_pasos.setWordWrap(True)
        cab = self.tabla_pasos.horizontalHeader()
        cab.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col, ancho in ((1, 190), (2, 70), (3, 250)):
            cab.setSectionResizeMode(col, QHeaderView.ResizeMode.Fixed)
            self.tabla_pasos.setColumnWidth(col, ancho)
        gl.addWidget(self.tabla_pasos, 2, 0)
        self.error_kh = _etiqueta_error()
        gl.addWidget(self.error_kh, 3, 0)
        dl.addWidget(g)

        g, gl = estilo.grupo("FS mínimos")
        self.fila_minimos = QWidget()
        fl = QHBoxLayout(self.fila_minimos)
        fl.setContentsMargins(0, 0, 0, 0)
        self.etiqueta_estatico = QLabel("")
        self.etiqueta_pseudo = QLabel("")
        for e in (self.etiqueta_estatico, self.etiqueta_pseudo):
            f = QFont("Segoe UI", 14)
            f.setBold(True)
            e.setFont(f)
            e.setStyleSheet("color:#000000;")
            fl.addWidget(e)
        fl.addStretch(1)
        gl.addWidget(self.fila_minimos, 0, 0)
        self.citas_minimos = QLabel("")
        self.citas_minimos.setWordWrap(True)
        self.citas_minimos.setStyleSheet("color:#6b6b6b;")
        gl.addWidget(self.citas_minimos, 1, 0)
        self.error_minimos = _etiqueta_error()
        gl.addWidget(self.error_minimos, 2, 0)
        dl.addWidget(g)
        dl.addStretch(1)

        documento.suscribir(self._refrescar)
        self._refrescar()

    @property
    def _proyecto(self):
        return self.documento.proyecto

    # ------------------------------------------------------------------ campos de la norma
    def _construir_campos(self):
        """Genera los campos desde `norma.campos()`; se rehace cuando cambia la norma."""
        lay = self.lay_datos
        while lay.count():
            w = lay.takeAt(0).widget()
            if w is not None:
                w.deleteLater()
        self.entradas.clear()
        self.notas_campo.clear()
        self._rechazados.clear()
        fila = 0
        for c in NORMAS[self._proyecto.norma].campos():
            et = estilo.etiqueta(estilo.subindices(c.etiqueta))
            et.setWordWrap(True)
            lay.addWidget(et, fila, 0)
            if c.tipo == "lista":
                w = QComboBox()
                textos = c.etiquetas or c.opciones
                for op, texto in zip(c.opciones, textos):
                    w.addItem(texto, op)
                w.activated.connect(lambda idx, k=c.clave, cb=w: self._lista_elegida(k, cb.itemData(idx)))
                if c.etiquetas:
                    w.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
                    w.setMinimumContentsLength(14)
                lay.addWidget(w, fila, 1, 1, 2)
            else:
                w = QLineEdit()
                w.setAlignment(Qt.AlignmentFlag.AlignRight)
                w.setPlaceholderText("" if c.defecto is None else num_corto(float(c.defecto)))
                w.setFixedWidth(110)
                w.textEdited.connect(lambda texto, k=c.clave: self._numero_editado(k, texto))
                lay.addWidget(w, fila, 1)
                if c.unidad:
                    lay.addWidget(estilo.nota(c.unidad), fila, 2)
            self.entradas[c.clave] = w
            fila += 1
            ayuda = c.ayuda
            if ayuda:
                n = estilo.nota(estilo.subindices(ayuda[0].upper() + ayuda[1:]))
                self.notas_campo[c.clave] = n
                lay.addWidget(n, fila, 1, 1, 2)
                fila += 1
        lay.setColumnStretch(1, 1)
        self._norma_construida = self._proyecto.norma

    def _norma_elegida(self, _i=None):
        norma = self.combo_norma.currentText()
        if norma in NORMAS and norma != self._proyecto.norma:
            self.documento.editar("Cambiar norma", lambda p: p.poner_norma(norma))

    def _condicion_elegida(self, _i=None):
        cond = self.combo_condicion.currentData()
        self.documento.editar("Cambiar condición", lambda p: setattr(p, "condicion", cond))

    def _lista_elegida(self, clave: str, opcion):
        self._editar(f"Cambiar {clave}", clave, lambda p: p.poner_sismo_dato(clave, opcion))

    def _numero_editado(self, clave: str, texto: str):
        if self._refrescando:
            return
        if texto.strip() == "":
            self._rechazados.pop(clave, None)
            self._editar(f"Editar {clave}", clave, lambda p: p.poner_sismo_dato(clave, None), fusionar=True)
            return
        try:
            valor = a_numero(texto, self._etiqueta(clave))
        except ValueError as e:
            self._rechazar(clave, texto, str(e))
            return
        self._editar(f"Editar {clave}", clave, lambda p: p.poner_sismo_dato(clave, valor), fusionar=True,
                     texto=texto)

    def _kv_editado(self, texto: str):
        if self._refrescando:
            return
        try:
            valor = 0.0 if texto.strip() == "" else a_numero(texto, "kv")
        except ValueError as e:
            self._rechazar("kv", texto, str(e))
            return
        self._editar("Editar kv", "kv", lambda p: p.poner_kv(valor), fusionar=True, texto=texto)

    def _etiqueta(self, clave: str) -> str:
        return next((c.etiqueta for c in NORMAS[self._proyecto.norma].campos() if c.clave == clave), clave)

    def _rechazar(self, clave: str, texto: str, motivo: str):
        self._rechazados[clave] = texto
        self.error_edicion.setText(motivo)
        self.error_edicion.show()
        self.mensaje(motivo)

    def _editar(self, descripcion: str, clave: str, fn, fusionar: bool = False, texto: str | None = None):
        try:
            self.documento.editar(descripcion, fn, fusionar=fusionar)
        except ValueError as e:
            self._rechazar(clave, texto if texto is not None else "", str(e))
            return
        self._rechazados.pop(clave, None)
        if not self._rechazados:
            self.error_edicion.hide()

    # ------------------------------------------------------------------ refresco
    def _refrescar(self):
        if self._refrescando:
            return
        self._refrescando = True
        try:
            p = self._proyecto
            if self._norma_construida != p.norma:
                self._construir_campos()
            norma = NORMAS[p.norma]
            self.combo_norma.setCurrentText(p.norma)
            self.combo_condicion.setCurrentIndex(self.combo_condicion.findData(p.condicion))
            self.etiqueta_norma.setText(f"<b>{norma.nombre}</b>")
            self._sincronizar_campos(p)
            self._sincronizar_kv(p)
            self._actualizar_derecha(p)
        finally:
            self._refrescando = False

    def _sincronizar_campos(self, p):
        efectivo = calculo_defectos(p)
        for c in NORMAS[p.norma].campos():
            w = self.entradas.get(c.clave)
            if w is None:
                continue
            valor = p.sismo["datos"].get(c.clave)
            if c.tipo == "lista":
                actual = valor if valor is not None else c.defecto
                i = w.findData(actual)
                if i >= 0 and w.currentIndex() != i:
                    w.setCurrentIndex(i)
            else:
                if c.clave in self._rechazados and w.text() == self._rechazados[c.clave]:
                    continue                                   # el usuario aún ve el valor que se rechazó
                texto = "" if valor is None else (valor if isinstance(valor, str) else num_corto(valor, 6))
                if w.text() != texto and not _equivalente(w.text(), valor):
                    w.setText(texto)
        # z_vi solo cuenta si la zona es VI
        if p.norma == "NEC" and "z_vi" in self.entradas:
            self.entradas["z_vi"].setEnabled(efectivo.get("zona") == "VI")
        # NSR-10: mínimo de la relación K_ST/a_max según el material elegido (Tabla H.5.2-1)
        if p.norma == "NSR-10" and "relacion" in self.entradas:
            minimo = MINIMO_RELACION_NSR10.get(efectivo.get("material", ""))
            if minimo is not None:
                self.entradas["relacion"].setPlaceholderText(num_corto(minimo))
                self.notas_campo["relacion"].setText(
                    f"Mínimo para el material elegido: {num(minimo, 2)} (Tabla H.5.2-1). Vacío usa ese mínimo.")

    def _sincronizar_kv(self, p):
        kv = p.sismo["kv"]
        texto = self.campo_kv.text()
        if "kv" in self._rechazados and texto == self._rechazados["kv"]:
            return                                             # el usuario aún ve el valor que se rechazó
        if (kv == 0 and texto.strip() == "") or _equivalente(texto, kv):
            return
        self.campo_kv.setText("" if kv == 0 else num_corto(kv, 6))

    # ------------------------------------------------------------------ resultados de la norma
    def _actualizar_derecha(self, p):
        norma = NORMAS[p.norma]
        datos = None
        try:
            datos = calculo.datos_de_norma(p.norma, p.sismo["datos"])
            coef = norma.coeficiente_sismico(datos, p.condicion)
        except ValueError as e:
            self.etiqueta_kh.setText("k<sub>h</sub> = -")
            self.nota_kh.setText("")
            self.tabla_pasos.setRowCount(0)
            self.tabla_pasos.hide()
            self.error_kh.setText(str(e)[0].upper() + str(e)[1:])
            self.error_kh.show()
        else:
            self.error_kh.hide()
            self.tabla_pasos.show()
            self.etiqueta_kh.setText(f"k<sub>h</sub> = {kh_texto(coef.kh)}")
            self.nota_kh.setText("Coeficiente sísmico horizontal de la condición pseudo-estática"
                                 + (" (sismo al 50 % por condición temporal)" if p.condicion == "temporal" else "")
                                 + ".")
            self._llenar_pasos(coef)
        try:
            if datos is None:
                datos = calculo.datos_de_norma(p.norma, p.sismo["datos"])
            fm = norma.fs_minimos(p.condicion, datos)
        except ValueError as e:
            self.fila_minimos.hide()
            self.citas_minimos.setText("")
            self.error_minimos.setText(str(e)[0].upper() + str(e)[1:])
            self.error_minimos.show()
        else:
            self.error_minimos.hide()
            self.fila_minimos.show()
            self.etiqueta_estatico.setText(f"Estático: {num(fm.estatico, 2)}")
            self.etiqueta_pseudo.setText(f"      Pseudo-estático: {num(fm.pseudoestatico, 2)}")
            self.citas_minimos.setText("<br>".join(f"{c.norma}, {c.referencia}" for c in fm.citas))

    def _llenar_pasos(self, coef):
        t = self.tabla_pasos
        t.setRowCount(len(coef.pasos))
        for i, paso in enumerate(coef.pasos):
            poner_celda(t, i, 0, paso.descripcion, False)
            t.item(i, 0).setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            poner_celda(t, i, 1, paso.formula, False)
            t.item(i, 1).setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            poner_celda(t, i, 2, num(paso.valor, 2), False)
            poner_celda(t, i, 3, _cita_texto(paso.cita), False)
            t.item(i, 3).setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        t.resizeRowsToContents()
        alto = t.horizontalHeader().height() + sum(t.rowHeight(i) for i in range(t.rowCount())) + 6
        t.setMinimumHeight(alto)
        t.setMaximumHeight(alto)


def calculo_defectos(p) -> dict:
    """Datos de la norma con los defectos aplicados (sin convertir ni validar)."""
    out = {}
    for c in NORMAS[p.norma].campos():
        v = p.sismo["datos"].get(c.clave)
        out[c.clave] = v if v is not None and v != "" else c.defecto
    return out


def _equivalente(texto: str, valor) -> bool:
    """True si el texto del campo ya representa a `valor` (para no reescribir lo que el usuario está tecleando)."""
    if valor is None:
        return texto.strip() == ""
    try:
        return abs(a_numero(texto) - float(valor)) < 1e-12
    except (ValueError, TypeError):
        return False
