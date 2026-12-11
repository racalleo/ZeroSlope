"""Formato de números y estados para mostrar resultados. Sin Qt.

Redondeo al mostrar: FS con 3 decimales, kh con 3, longitudes y tonf con 3, ángulos con 2. Nunca notación científica.
El redondeo es el estándar de Python (mitad al par sobre el valor binario: 1.2345 se muestra "1.234").
"""

from __future__ import annotations

import math

FS_SIN_MECANISMO = 100.0
TEXTO_SIN_MECANISMO = "> 100 (sin mecanismo de falla)"
TEXTO_SIN_RESULTADO = "sin resultado"

# estado de `Verificacion` -> (texto en pantalla, clave de qtk.COLOR_FILA)
_ESTADOS = {"cumple": ("Cumple", "cumple"), "no cumple": ("No cumple", "nocumple"),
            "inestable": ("Inestable", "nocumple"), "sin resultado": ("Sin resultado", "total")}
# colores (texto, fondo) de cada estado; los mismos de qtk.COLOR_FILA (se repiten para no importar Qt aquí)
_COLORES = {"cumple": ("#145a32", "#e9f7ef"), "nocumple": ("#922b21", "#fdecea"), "total": ("#333333", "#eeeeee")}


def num(v: float | None, dec: int = 3) -> str:
    """Número con `dec` decimales y punto decimal; sin notación científica ni "-0"."""
    if v is None or not math.isfinite(v):
        return "-"
    t = f"{v:.{dec}f}"
    if t.lstrip("-").strip("0.") == "":
        t = f"{0:.{dec}f}"
    return t


def num_corto(v: float, dec: int = 3) -> str:
    """Como `num`, pero sin ceros finales (para datos de entrada: 12.5, 0.3)."""
    t = num(v, dec)
    if "." in t:
        t = t.rstrip("0").rstrip(".")
    return t


def fs_texto(fs: float | None) -> str:
    """FS para mostrar: 3 decimales; a partir de 100, "sin mecanismo de falla"; None, "sin resultado"."""
    if fs is None:
        return TEXTO_SIN_RESULTADO
    if not math.isfinite(fs) or fs >= FS_SIN_MECANISMO:
        return TEXTO_SIN_MECANISMO
    return num(fs, 3)


def kh_texto(kh: float | None) -> str:
    return num(kh, 3)


def margen_texto(margen: float | None) -> str:
    """Margen fs/minimo - 1 en porcentaje con un decimal y signo."""
    if margen is None or not math.isfinite(margen):
        return "-"
    return f"{margen * 100:+.1f} %"


def estado_color(estado: str, tema=None) -> tuple[str, str]:
    """(texto de color, color de fondo) del estado de una verificación, como `qtk.COLOR_FILA`:
    cumple verde, no cumple e inestable rojo, sin resultado gris. Con `tema` (de `gui.tema`) usa sus colores;
    sin él, los del tema claro (papel)."""
    clave = _ESTADOS[estado][1]
    if tema is None:
        return _COLORES[clave]
    fg, bg, _borde = {"cumple": tema.cumple, "nocumple": tema.nocumple, "total": tema.info}[clave]
    return fg, bg


def estado_global(estados) -> str:
    """Estado de una condición a partir de los de sus métodos: "inestable" si alguno lo es; si no, "no cumple" si
    alguno no cumple; "sin resultado" si alguno no lo tiene (no se puede afirmar que cumple); si no, "cumple"."""
    estados = list(estados)
    for malo in ("inestable", "no cumple", "sin resultado"):
        if malo in estados:
            return malo
    return "cumple" if estados else "sin resultado"


def estado_texto(estado: str) -> str:
    return _ESTADOS[estado][0]


def num_u(v: float | None, magnitud: str, sistema: str, dec: int | None = None) -> str:
    """Valor interno (tonf, m) convertido al sistema y con sus decimales (o `dec`)."""
    from . import unidades
    if v is None:
        return "-"
    return num(unidades.convertir(v, magnitud, sistema), unidades.decimales(magnitud, sistema) if dec is None else dec)


def a_numero(texto, nombre: str = "el valor") -> float:
    """Convierte el texto de un campo en número finito (acepta coma decimal); ValueError en español."""
    if isinstance(texto, bool):
        raise ValueError(f"{nombre} debe ser un número")
    if isinstance(texto, (int, float)):
        v = float(texto)
    else:
        try:
            v = float(str(texto).strip().replace(",", "."))
        except ValueError:
            raise ValueError(f"{nombre}: «{texto}» no es un número") from None
    if not math.isfinite(v):
        raise ValueError(f"{nombre}: «{texto}» no es un número finito")
    return v
