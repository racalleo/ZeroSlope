"""Base común de las ventanas de definición: título, márgenes iguales, Aceptar y Cancelar abajo a la derecha, Esc
cancela y el tamaño se recuerda durante la sesión.

Transacción: al mostrarse abre un grupo en el `Documento`; los cambios se ven en vivo, Aceptar deja un solo paso de
deshacer y Cancelar (o Esc, o la X) restaura todo. Las ventanas con `transaccional = False` no abren grupo.
"""

from __future__ import annotations

from PySide6.QtCore import QSize
from PySide6.QtWidgets import QApplication, QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from .. import estilo, marca

_TAMANOS: dict[str, QSize] = {}          # tamaño de cada ventana durante la sesión


class DialogoDefinir(QDialog):
    transaccional = True
    solo_cerrar = False                  # True: un único botón Cerrar (los cambios ya están aplicados)
    TAMANO = (640, 420)                  # tamaño la primera vez
    MARGEN = 10

    def __init__(self, documento, titulo: str, parent=None, mensaje=None):
        super().__init__(parent)
        self.documento = documento
        self.titulo = titulo
        self._avisar = mensaje or (lambda texto: None)
        self._en_grupo = False
        self._tamano_puesto = False
        self.setWindowTitle(titulo)
        self.setWindowIcon(marca.icono())

        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(self.MARGEN, self.MARGEN, self.MARGEN, self.MARGEN)
        raiz.setSpacing(6)
        self.cuerpo = QVBoxLayout()
        self.cuerpo.setContentsMargins(0, 0, 0, 0)
        self.cuerpo.setSpacing(6)
        raiz.addLayout(self.cuerpo, 1)

        self.etiqueta_mensaje = QLabel("")
        self.etiqueta_mensaje.setWordWrap(True)
        estilo.poner_caja(self.etiqueta_mensaje, "nocumple")
        self.etiqueta_mensaje.hide()
        raiz.addWidget(self.etiqueta_mensaje)

        self.fila_botones = QHBoxLayout()
        self.fila_botones.addStretch(1)
        self.boton_aceptar = QPushButton("Cerrar" if self.solo_cerrar else "Aceptar")
        self.boton_aceptar.setMinimumWidth(96)
        self.boton_aceptar.clicked.connect(self.accept)
        self.fila_botones.addWidget(self.boton_aceptar)
        self.boton_cancelar = None
        if not self.solo_cerrar:
            self.boton_aceptar.setProperty("primario", True)
            self.boton_cancelar = QPushButton("Cancelar")
            self.boton_cancelar.setMinimumWidth(96)
            self.boton_cancelar.clicked.connect(self.reject)
            self.fila_botones.addWidget(self.boton_cancelar)
        raiz.addLayout(self.fila_botones)

    # ------------------------------------------------------------------ mensajes de validación
    def mensaje(self, texto: str) -> None:
        """El motivo de un dato rechazado se ve en la propia ventana (y en la barra de estado)."""
        self.etiqueta_mensaje.setText(texto[:1].upper() + texto[1:])
        self.etiqueta_mensaje.setVisible(bool(texto))
        self._avisar(texto)

    def borrar_mensaje(self) -> None:
        self.etiqueta_mensaje.setText("")
        self.etiqueta_mensaje.hide()

    # ------------------------------------------------------------------ abrir y cerrar
    def showEvent(self, e):  # noqa: N802
        if not self._tamano_puesto:
            self._tamano_puesto = True
            self.resize(_TAMANOS.get(type(self).__name__, QSize(*self.TAMANO)))
        if not e.spontaneous():
            self.borrar_mensaje()
            # Enter confirma el campo, no cierra la ventana (salvo donde se pida un botón predeterminado)
            for b in self.findChildren(QPushButton):
                b.setAutoDefault(False)
            if self.transaccional and not self._en_grupo and not self.documento.en_grupo:
                self.documento.iniciar_grupo(self.titulo)
                self._en_grupo = True
        super().showEvent(e)

    def done(self, resultado: int) -> None:
        foco = QApplication.focusWidget()
        if resultado and foco is not None and self.isAncestorOf(foco):
            foco.clearFocus()                            # confirma lo que se estaba escribiendo
        _TAMANOS[type(self).__name__] = self.size()
        if self._en_grupo:
            self._en_grupo = False
            if resultado:
                self.documento.aceptar_grupo()
            else:
                self.documento.cancelar_grupo()
        super().done(resultado)
