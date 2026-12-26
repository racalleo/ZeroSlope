r"""Documentos de ayuda (PDF) del programa. Sin Qt.

En desarrollo viven en `taludes/ayuda/`. En el programa instalado se espera la carpeta `ayuda` junto al ejecutable
(`sys._MEIPASS` en PyInstaller de un archivo, o la carpeta del .exe). El empaquetado real es de la fase 9.
"""
from __future__ import annotations

import sys
from pathlib import Path

from . import rutas

# (título del menú, nombre del archivo)
DOCUMENTOS = (
    ("Manual de inicio rápido", "Manual_inicio_rapido_ZeroSlope.pdf"),
    ("Validación del programa", "Validacion_ZeroSlope.pdf"),
    ("Revisión normativa", "Revision_normativa_ZeroSlope.pdf"),
    ("Memoria de ejemplo", "Memoria_ejemplo.pdf"),
)


def carpeta() -> Path:
    """Carpeta con los PDF de ayuda."""
    if rutas.empaquetado():
        junto_al_exe = Path(sys.executable).parent / "ayuda"      # instalador: <app>\ayuda
        if junto_al_exe.is_dir():
            return junto_al_exe
        base = getattr(sys, "_MEIPASS", None)
        return Path(base) / "ayuda" if base else junto_al_exe
    return Path(__file__).parent / "ayuda"


def documentos() -> list[tuple[str, Path]]:
    """(título, ruta) de los PDF de ayuda que existen."""
    c = carpeta()
    return [(t, c / n) for t, n in DOCUMENTOS if (c / n).is_file()]
