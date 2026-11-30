"""Análisis de un círculo: discretización más Fellenius y Bishop."""

from __future__ import annotations

from dataclasses import dataclass

from .dovelas import Discretizacion, discretizar
from .metodos import ResultadoFS, bishop, fellenius
from .modelo import Circulo, Modelo


@dataclass(frozen=True)
class AnalisisCirculo:
    circulo: Circulo
    discretizacion: Discretizacion
    fellenius: ResultadoFS | None      # None si el círculo no es válido
    bishop: ResultadoFS | None


def analizar_circulo(modelo: Modelo, circulo: Circulo, *, n: int = 30, kh: float = 0.0, kv: float = 0.0,
                     variante: str = "clasica") -> AnalisisCirculo:
    """Discretiza el círculo y calcula Fellenius y Bishop. Un círculo inválido nunca da un FS."""
    disc = discretizar(modelo, circulo, n)
    if not disc.valida:
        return AnalisisCirculo(circulo, disc, None, None)
    return AnalisisCirculo(
        circulo, disc,
        fellenius(disc.dovelas, circulo.R, variante=variante, kh=kh, kv=kv),
        bishop(disc.dovelas, circulo.R, kh=kh, kv=kv))
