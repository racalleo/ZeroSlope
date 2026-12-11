r"""Configuración global del usuario (tema de color y sistema de unidades), en %LOCALAPPDATA%\ZeroSlope\config.json.

Sin Qt. Tolera archivo ausente, dañado o con valores no válidos: en esos casos devuelve los valores por omisión.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import rutas

NOMBRE_ARCHIVO = "config.json"
TEMAS = ("claro", "oscuro")
UNIDADES = ("tonf", "kN", "kgf")
OMISION = {"tema": "claro", "unidades": "tonf"}


def ruta_defecto() -> Path:
    return rutas.datos_usuario() / NOMBRE_ARCHIVO


def cargar(ruta: str | Path | None = None) -> dict:
    """Configuración guardada (siempre con las claves `tema` y `unidades`)."""
    cfg = dict(OMISION)
    try:
        with open(ruta or ruta_defecto(), encoding="utf-8") as f:
            leido = json.load(f)
    except (OSError, ValueError):
        return cfg
    if isinstance(leido, dict):
        if leido.get("tema") in TEMAS:
            cfg["tema"] = leido["tema"]
        if leido.get("unidades") in UNIDADES:
            cfg["unidades"] = leido["unidades"]
    return cfg


def guardar(cfg: dict, ruta: str | Path | None = None) -> bool:
    """Guarda la configuración; devuelve False si no se pudo escribir (no es un error grave)."""
    datos = {**OMISION, **{k: v for k, v in cfg.items() if k in OMISION}}
    try:
        destino = Path(ruta) if ruta else ruta_defecto()
        destino.parent.mkdir(parents=True, exist_ok=True)
        with open(destino, "w", encoding="utf-8") as f:
            json.dump(datos, f, indent=2, ensure_ascii=False)
    except OSError:
        return False
    return True


def actualizar(**campos) -> dict:
    """Cambia campos de la configuración guardada y la escribe."""
    cfg = {**cargar(), **campos}
    guardar(cfg)
    return cfg
