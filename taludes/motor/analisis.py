"""Análisis de un círculo: discretización más los métodos de equilibrio límite elegidos."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from .dovelas import Discretizacion, discretizar
from .gle import janbu, morgenstern_price, spencer
from .metodos import ResultadoFS, bishop, fellenius
from .modelo import Circulo, Modelo

# Registro único de métodos: (clave, nombre). El orden es el de presentación.
METODOS: tuple[tuple[str, str], ...] = (
    ("bishop", "Bishop simplificado"),
    ("fellenius", "Fellenius"),
    ("janbu", "Janbu corregido"),
    ("spencer", "Spencer"),
    ("mp", "Morgenstern-Price"),
)
CLAVES_METODOS = tuple(c for c, _ in METODOS)
NOMBRES_METODOS = dict(METODOS)
# Nombre corto para mensajes del motor (descartados, avisos de borde)
NOMBRES_CORTOS = {"bishop": "Bishop", "fellenius": "Fellenius", "janbu": "Janbu", "spencer": "Spencer",
                  "mp": "Morgenstern-Price"}
METODOS_DEFECTO = ("fellenius", "bishop")        # los de siempre: el motor sin opciones no cambia
RIGUROSOS = ("janbu", "spencer", "mp")


def validar_metodos(metodos: Sequence[str]) -> tuple[str, ...]:
    """Claves válidas, sin repetir y en el orden del registro; ValueError en español si hay una desconocida o
    ninguna."""
    pedidos = list(metodos)
    desconocidos = [m for m in pedidos if m not in NOMBRES_METODOS]
    if desconocidos:
        raise ValueError(f"método desconocido: {desconocidos[0]!r}")
    if not pedidos:
        raise ValueError("elija al menos un método de cálculo")
    return tuple(c for c in CLAVES_METODOS if c in pedidos)


@dataclass(frozen=True)
class AnalisisCirculo:
    circulo: Circulo
    discretizacion: Discretizacion
    fellenius: ResultadoFS | None = None     # None si el círculo no es válido o el método no se calculó
    bishop: ResultadoFS | None = None
    janbu: ResultadoFS | None = None
    spencer: ResultadoFS | None = None
    mp: ResultadoFS | None = None

    def resultado(self, metodo: str) -> ResultadoFS | None:
        if metodo not in NOMBRES_METODOS:
            raise ValueError(f"método desconocido: {metodo!r}")
        return getattr(self, metodo)


def analizar_circulo(modelo: Modelo, circulo: Circulo, *, n: int = 30, kh: float = 0.0, kv: float = 0.0,
                     variante: str = "clasica",
                     metodos: Sequence[str] = METODOS_DEFECTO) -> AnalisisCirculo:
    """Discretiza el círculo y calcula solo los métodos elegidos. Un círculo inválido nunca da un FS."""
    metodos = validar_metodos(metodos)
    disc = discretizar(modelo, circulo, n)
    if not disc.valida:
        return AnalisisCirculo(circulo, disc)
    d, R = disc.dovelas, circulo.R
    calculo = {
        "fellenius": lambda: fellenius(d, R, variante=variante, kh=kh, kv=kv),
        "bishop": lambda: bishop(d, R, kh=kh, kv=kv),
        "janbu": lambda: janbu(d, R, kh=kh, kv=kv),
        "spencer": lambda: spencer(d, R, kh=kh, kv=kv),
        "mp": lambda: morgenstern_price(d, R, kh=kh, kv=kv),
    }
    return AnalisisCirculo(circulo, disc, **{m: calculo[m]() for m in metodos})
