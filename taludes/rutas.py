r"""Rutas del programa instalado frente al de desarrollo. Sin Qt.

El programa instalado (PyInstaller) vive en una carpeta de solo lectura (C:\Program Files): todo lo que necesite
escribir (por ejemplo la caché de Tectonic) va a %LOCALAPPDATA%\ZeroSlope.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path


def empaquetado() -> bool:
    return bool(getattr(sys, "frozen", False))


def datos_usuario() -> Path:
    r"""%LOCALAPPDATA%\ZeroSlope (se crea si falta)."""
    base = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
    d = base / "ZeroSlope"
    d.mkdir(parents=True, exist_ok=True)
    return d
