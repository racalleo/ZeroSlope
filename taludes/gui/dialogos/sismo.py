"""Definir > Norma y sismo."""

from __future__ import annotations

from ..panel_sismo import PanelSismo
from .base import DialogoDefinir


class DialogoSismo(DialogoDefinir):
    TAMANO = (1040, 540)

    def __init__(self, documento, parent=None, mensaje=None):
        super().__init__(documento, "Norma y sismo", parent, mensaje)
        self.panel = PanelSismo(documento, mensaje or (lambda texto: None))
        self.cuerpo.addWidget(self.panel, 1)
