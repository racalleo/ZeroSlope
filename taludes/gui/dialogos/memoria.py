"""Memoria de cálculo: las cuatro subpestañas y Generar memoria. Los cambios se aplican en vivo (no hay
transacción) y el botón es Cerrar."""

from __future__ import annotations

from ..panel_memoria import PanelMemoria
from .base import DialogoDefinir


class DialogoMemoria(DialogoDefinir):
    transaccional = False
    solo_cerrar = True
    TAMANO = (1060, 660)
    EMPRESA, CONTENIDO = 0, 3

    def __init__(self, documento, parent=None, mensaje=None, carpeta_perfil=None):
        super().__init__(documento, "Memoria de cálculo", parent, mensaje)
        self.panel = PanelMemoria(documento, mensaje or (lambda texto: None), carpeta_perfil)
        self.cuerpo.addWidget(self.panel, 1)

    def elegir(self, indice: int) -> None:
        self.panel.subpestanas.setCurrentIndex(indice)

    def reject(self):
        if not self.panel.generando:          # mientras se compila el PDF no se cierra
            super().reject()

    def accept(self):
        if not self.panel.generando:
            super().accept()
