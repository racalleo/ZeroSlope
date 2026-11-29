"""Métodos de equilibrio límite sobre una lista de dovelas dada.

Todas las sumas se expresan como momentos divididos por el radio R (tonf por metro de profundidad), igual que las
tablas de la memoria. Fórmulas: docs/bases_de_calculo.md, secciones 3 a 6.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from .modelo import Dovela

VARIANTES_FELLENIUS = {"clasica": "Fellenius (clásica)", "hvorslev": "Fellenius (Hvorslev)"}


@dataclass(frozen=True)
class Aviso:
    """Advertencia sobre la fiabilidad del resultado.

    codigo: "m_alfa_bajo" | "m_alfa_no_positivo" | "sin_momento_actuante" | "sin_convergencia"
            | "normal_efectiva_negativa"
    """

    codigo: str
    mensaje: str
    dovela: int | None = None


@dataclass(frozen=True)
class FilaDovela:
    """Términos de una dovela (tonf, momentos divididos por R)."""

    numero: int
    actuante: float
    sismo: float
    resistente: float
    m_alfa: float | None = None


@dataclass(frozen=True)
class ResultadoFS:
    metodo: str
    fs: float | None
    suma_resistente: float
    suma_actuante: float
    iteraciones: int
    filas: tuple[FilaDovela, ...]
    avisos: tuple[Aviso, ...]


def fellenius(dovelas: Sequence[Dovela], R: float, *, variante: str = "clasica",
              kh: float = 0.0, kv: float = 0.0, M_externo: float = 0.0) -> ResultadoFS:
    """Método ordinario de Fellenius.

    variante "clasica":  N' = W'·cos α − u·Δl
    variante "hvorslev": N' = W'·cos α − u·Δl·cos² α   (la del informe de la PUCE)
    con W' = W·(1 − kv). El sismo horizontal kh·W actúa con brazo d; M_externo entra como M_externo / R.
    """
    if variante not in VARIANTES_FELLENIUS:
        raise ValueError(f"variante debe ser 'clasica' o 'hvorslev' (se recibió {variante!r})")
    _validar(dovelas, R, kh, kv)

    filas, avisos = [], []
    for i, dv in enumerate(dovelas, start=1):
        a, p = math.radians(dv.alfa), math.radians(dv.phi)
        w = dv.W * (1.0 - kv)
        dl = dv.largo_base
        presion = dv.u * dl * (math.cos(a) ** 2 if variante == "hvorslev" else 1.0)
        normal = w * math.cos(a) - presion
        if normal < 0 and dv.phi > 0:
            avisos.append(Aviso("normal_efectiva_negativa",
                                f"Dovela {i}: la normal efectiva es negativa ({normal:.2f} tonf); la presión de "
                                "poros supera la componente normal del peso. Revise el nivel freático.", i))
        filas.append(FilaDovela(numero=i, actuante=w * math.sin(a), sismo=_sismo(dv, kh, R),
                                resistente=dv.c * dl + normal * math.tan(p)))

    return _resultado(VARIANTES_FELLENIUS[variante], filas, avisos, R, M_externo, iteraciones=0)


def _sismo(dv: Dovela, kh: float, R: float) -> float:
    return kh * dv.W * dv.d / R


def _validar(dovelas: Sequence[Dovela], R: float, kh: float, kv: float) -> None:
    if not dovelas:
        raise ValueError("la lista de dovelas está vacía")
    if R <= 0:
        raise ValueError(f"R debe ser mayor que 0 (se recibió {R})")
    if not 0 <= kh < 1:
        raise ValueError(f"kh debe estar entre 0 y 1 (se recibió {kh})")
    if not 0 <= kv < 1:
        raise ValueError(f"kv debe estar entre 0 y 1 (se recibió {kv})")


def _denominador(filas: Sequence[FilaDovela], R: float, M_externo: float) -> float:
    return sum(f.actuante + f.sismo for f in filas) + M_externo / R


def _aviso_sin_momento(denominador: float) -> Aviso:
    return Aviso("sin_momento_actuante",
                 f"El momento actuante total es {denominador:.2f} tonf (≤ 0): la masa no tiende a deslizar "
                 "en este círculo y el FS no está definido.")


def _resultado(metodo: str, filas: list[FilaDovela], avisos: list[Aviso], R: float, M_externo: float,
               iteraciones: int) -> ResultadoFS:
    actuante = _denominador(filas, R, M_externo)
    resistente = sum(f.resistente for f in filas)
    if actuante <= 0:
        return ResultadoFS(metodo, None, resistente, actuante, iteraciones, tuple(filas),
                           tuple(avisos) + (_aviso_sin_momento(actuante),))
    return ResultadoFS(metodo, resistente / actuante, resistente, actuante, iteraciones, tuple(filas), tuple(avisos))
