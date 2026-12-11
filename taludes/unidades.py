"""Sistemas de unidades de presentación (sin Qt): "tonf, m" (el interno), "kN, m" y "kgf, m".

El motor, el cálculo y el archivo del proyecto trabajan siempre en el sistema interno (tonf, m). Estas funciones
convierten solo al mostrar o al leer un campo de edición. La longitud (m) y los ángulos no cambian.
1 tonf = 9.80665 kN = 1000 kgf.
"""

from __future__ import annotations

SISTEMAS = ("tonf", "kN", "kgf")
INTERNO = "tonf"
ETIQUETA_SISTEMA = {"tonf": "tonf, m", "kN": "kN, m", "kgf": "kgf, m"}
FACTOR_FUERZA = {"tonf": 1.0, "kN": 9.80665, "kgf": 1000.0}      # unidades del sistema por tonf

# magnitud -> {sistema: etiqueta}. fuerza = fuerza por metro de profundidad (análisis plano)
ETIQUETAS = {
    "fuerza": {"tonf": "tonf/m", "kN": "kN/m", "kgf": "kgf/m"},
    "presion": {"tonf": "tonf/m²", "kN": "kPa", "kgf": "kgf/m²"},          # presión, esfuerzo y cohesión
    "peso_unitario": {"tonf": "tonf/m³", "kN": "kN/m³", "kgf": "kgf/m³"},
    "momento": {"tonf": "tonf·m/m", "kN": "kN·m/m", "kgf": "kgf·m/m"},
}
# etiquetas para LaTeX (memoria): el mismo texto con exponentes en modo matemático
ETIQUETAS_LATEX = {
    "fuerza": {"tonf": "tonf/m", "kN": "kN/m", "kgf": "kgf/m"},
    "presion": {"tonf": "tonf/m$^2$", "kN": "kPa", "kgf": "kgf/m$^2$"},
    "peso_unitario": {"tonf": "tonf/m$^3$", "kN": "kN/m$^3$", "kgf": "kgf/m$^3$"},
    "momento": {"tonf": r"tonf$\cdot$m/m", "kN": r"kN$\cdot$m/m", "kgf": r"kgf$\cdot$m/m"},
}
# decimales para mostrar sin ruido (kgf es 1000 veces mayor que tonf)
DECIMALES = {"tonf": 3, "kN": 3, "kgf": 1}
MAGNITUDES = tuple(ETIQUETAS)


def _validar(magnitud: str, sistema: str) -> None:
    if magnitud not in ETIQUETAS:
        raise ValueError(f"magnitud desconocida: {magnitud!r}")
    if sistema not in SISTEMAS:
        raise ValueError(f"sistema de unidades desconocido: {sistema!r}")


def convertir(valor: float, magnitud: str, sistema: str, sentido: str = "de_interna") -> float:
    """Convierte `valor` entre el sistema interno (tonf, m) y `sistema`.

    sentido "de_interna": del interno a `sistema` (para mostrar); "a_interna": de `sistema` al interno (para guardar).
    Con "tonf" es la identidad exacta. El resultado se redondea a 12 cifras significativas para quitar el ruido de
    la coma flotante (98.0665 kN es 10 tonf, no 10.000000000000002).
    """
    _validar(magnitud, sistema)
    if sentido not in ("de_interna", "a_interna"):
        raise ValueError(f"sentido desconocido: {sentido!r}")
    if sistema == INTERNO:
        return valor
    f = FACTOR_FUERZA[sistema]
    r = valor * f if sentido == "de_interna" else valor / f
    return float(f"{r:.12g}")


def etiqueta(magnitud: str, sistema: str, latex: bool = False) -> str:
    _validar(magnitud, sistema)
    return (ETIQUETAS_LATEX if latex else ETIQUETAS)[magnitud][sistema]


def decimales(magnitud: str, sistema: str) -> int:
    _validar(magnitud, sistema)
    return DECIMALES[sistema]


def etiquetas(sistema: str) -> dict[str, str]:
    """{magnitud: etiqueta} del sistema (para armar encabezados con `str.format_map`)."""
    return {m: etiqueta(m, sistema) for m in MAGNITUDES}


def texto_sistema(sistema: str) -> str:
    if sistema not in SISTEMAS:
        raise ValueError(f"sistema de unidades desconocido: {sistema!r}")
    return ETIQUETA_SISTEMA[sistema]
