"""Datos de entrada del motor: la dovela.

Unidades MKS: m, tonf (por metro de profundidad), tonf/m², grados.
"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Dovela:
    """Una dovela del círculo de falla.

    b      ancho horizontal (m), > 0
    alfa   inclinación de la base (grados), -90 < alfa < 90; positiva si la base sube hacia la cresta
    W      peso (tonf/m), >= 0
    c      cohesión efectiva c' (tonf/m²), >= 0
    phi    ángulo de fricción efectivo φ' (grados), 0 <= phi < 90
    u      presión de poros en la base (tonf/m²), >= 0
    d      brazo vertical de la fuerza sísmica, del centro del círculo al centroide (m)
    Q      carga externa sobre la dovela (tonf/m), >= 0; pesa pero no recibe fuerza sísmica
    dl     longitud de la base (m); si es None se calcula como b / cos(alfa)
    """

    b: float
    alfa: float
    W: float
    c: float
    phi: float
    u: float = 0.0
    d: float = 0.0
    Q: float = 0.0
    dl: float | None = None

    def __post_init__(self) -> None:
        for campo in ("b", "alfa", "W", "c", "phi", "u", "d", "Q", "dl"):
            valor = getattr(self, campo)
            if valor is not None:
                _exigir(math.isfinite(valor), campo, "debe ser un número finito", valor)
        _exigir(self.b > 0, "b", "debe ser mayor que 0", self.b)
        _exigir(-90 < self.alfa < 90, "alfa", "debe estar entre -90 y 90 grados (sin incluirlos)", self.alfa)
        _exigir(self.W >= 0, "W", "no puede ser negativo", self.W)
        _exigir(self.c >= 0, "c", "no puede ser negativa", self.c)
        _exigir(0 <= self.phi < 90, "phi", "debe estar entre 0 y 90 grados (sin incluir 90)", self.phi)
        _exigir(self.u >= 0, "u", "no puede ser negativa", self.u)
        _exigir(self.Q >= 0, "Q", "no puede ser negativa", self.Q)
        if self.dl is not None:
            _exigir(self.dl > 0, "dl", "debe ser mayor que 0", self.dl)

    @property
    def largo_base(self) -> float:
        """Longitud de la base Δl (m)."""
        if self.dl is not None:
            return self.dl
        return self.b / math.cos(math.radians(self.alfa))


def _exigir(condicion: bool, campo: str, regla: str, valor: float) -> None:
    if not condicion:
        raise ValueError(f"{campo} {regla} (se recibió {valor})")
