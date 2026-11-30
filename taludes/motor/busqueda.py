"""Búsqueda del círculo crítico: grilla de centros y radios definidos por niveles de tangencia.

Para cada centro (xc, yc) y cada nivel de tangencia y_t, el círculo tiene R = yc - y_t (tangente a la recta y = y_t).
El crítico se guarda por separado para Fellenius y para Bishop.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field

from .analisis import AnalisisCirculo, analizar_circulo
from .modelo import Circulo, Modelo, _exigir


def _reparto(a: float, b: float, n: int) -> list[float]:
    """n valores de a a b, ambos incluidos; con n = 1 solo a."""
    if n == 1:
        return [a]
    return [a + (b - a) * i / (n - 1) for i in range(n)]


def _entero_positivo(valor: int, nombre: str) -> None:
    _exigir(isinstance(valor, int) and not isinstance(valor, bool) and valor >= 1, nombre,
            "debe ser un entero mayor o igual que 1", valor)


@dataclass(frozen=True)
class GrillaCentros:
    """Grilla regular de centros. Con nx = 1 se usa x_min (igual con ny e y_min)."""

    x_min: float
    x_max: float
    y_min: float
    y_max: float
    nx: int
    ny: int

    def __post_init__(self) -> None:
        for campo in ("x_min", "x_max", "y_min", "y_max"):
            _exigir(math.isfinite(getattr(self, campo)), campo, "debe ser un número finito", getattr(self, campo))
        _exigir(self.x_min <= self.x_max, "x_min", "no puede ser mayor que x_max", self.x_min)
        _exigir(self.y_min <= self.y_max, "y_min", "no puede ser mayor que y_max", self.y_min)
        _entero_positivo(self.nx, "nx")
        _entero_positivo(self.ny, "ny")

    def centros(self) -> list[tuple[float, float]]:
        xs = _reparto(self.x_min, self.x_max, self.nx)
        ys = _reparto(self.y_min, self.y_max, self.ny)
        return [(x, y) for x in xs for y in ys]


@dataclass(frozen=True)
class Tangencias:
    """Niveles de tangencia y_t entre y_min y y_max. Con pasos = 1 se usa y_min."""

    y_min: float
    y_max: float
    pasos: int

    def __post_init__(self) -> None:
        for campo in ("y_min", "y_max"):
            _exigir(math.isfinite(getattr(self, campo)), campo, "debe ser un número finito", getattr(self, campo))
        _exigir(self.y_min <= self.y_max, "y_min", "no puede ser mayor que y_max", self.y_min)
        _entero_positivo(self.pasos, "pasos")

    def niveles(self) -> list[float]:
        return _reparto(self.y_min, self.y_max, self.pasos)


@dataclass(frozen=True)
class OpcionesBusqueda:
    n_dovelas: int = 30
    kh: float = 0.0
    kv: float = 0.0
    variante: str = "clasica"
    profundidad_min: float = 0.5
    peso_min: float = 0.0
    refinar: bool = True


@dataclass(frozen=True)
class FsCentro:
    """Menor FS de cada método entre los radios válidos de un centro (None si ninguno es válido)."""

    xc: float
    yc: float
    fs_fellenius: float | None
    fs_bishop: float | None


@dataclass(frozen=True)
class ResultadoBusqueda:
    critico_fellenius: AnalisisCirculo | None
    critico_bishop: AnalisisCirculo | None
    mapa: tuple[FsCentro, ...]          # de la grilla principal (no la refinada)
    evaluados: int                      # círculos analizados, incluidos los del refinamiento
    validos: int
    descartados: dict[str, int]         # motivo -> cantidad
    cancelada: bool


@dataclass
class _Estado:
    modelo: Modelo
    opciones: OpcionesBusqueda
    critico_f: AnalisisCirculo | None = None
    critico_b: AnalisisCirculo | None = None
    evaluados: int = 0
    validos: int = 0
    descartados: dict[str, int] = field(default_factory=dict)

    def descartar(self, motivo: str) -> None:
        self.descartados[motivo] = self.descartados.get(motivo, 0) + 1

    def evaluar(self, circulo: Circulo) -> tuple[float | None, float | None]:
        """Analiza un círculo, aplica los filtros y actualiza los críticos. Devuelve (FS Fellenius, FS Bishop)."""
        op, modelo = self.opciones, self.modelo
        self.evaluados += 1
        a = analizar_circulo(modelo, circulo, n=op.n_dovelas, kh=op.kh, kv=op.kv, variante=op.variante)
        d = a.discretizacion
        if not d.valida:
            self.descartar(d.motivo)
            return None, None
        sup, xc, yc, R = modelo.superficie, circulo.xc, circulo.yc, circulo.R
        profundidad = 0.0
        for x0, x1 in zip(d.bordes, d.bordes[1:]):
            xm = (x0 + x1) / 2
            y_base = yc - math.sqrt(max(R * R - (xm - xc) ** 2, 0.0))
            profundidad = max(profundidad, sup.y_en(xm) - y_base)
        if profundidad < op.profundidad_min:
            self.descartar("muy superficial")
            return None, None
        if sum(dv.W for dv in d.dovelas) < op.peso_min:
            self.descartar("peso menor al mínimo")
            return None, None
        self.validos += 1
        fs_f = a.fellenius.fs if a.fellenius is not None else None
        fs_b = a.bishop.fs if a.bishop is not None else None
        if fs_f is None:
            self.descartar("Fellenius sin solución")
        elif self.critico_f is None or fs_f < self.critico_f.fellenius.fs:
            self.critico_f = a
        if fs_b is None:
            self.descartar("Bishop sin solución")
        elif self.critico_b is None or fs_b < self.critico_b.bishop.fs:
            self.critico_b = a
        return fs_f, fs_b


def _menor(a: float | None, b: float | None) -> float | None:
    if a is None:
        return b
    return a if b is None or a <= b else b


def buscar(modelo: Modelo, grilla: GrillaCentros, tangencias: Tangencias,
           opciones: OpcionesBusqueda = OpcionesBusqueda(),
           progreso: Callable[[float], bool] | None = None) -> ResultadoBusqueda:
    """Busca el círculo de menor FS de cada método.

    progreso(fraccion) se llama al terminar cada centro; si devuelve False la búsqueda se cancela y se devuelve lo
    mejor encontrado hasta ese momento (sin refinar). Los niveles con y_t >= yc se saltan sin contarse.
    """
    est = _Estado(modelo, opciones)
    centros = grilla.centros()
    niveles = tangencias.niveles()
    mapa: list[FsCentro] = []
    cancelada = False
    for i, (xc, yc) in enumerate(centros):
        mejor_f = mejor_b = None
        for yt in niveles:
            if yt >= yc:
                continue
            fs_f, fs_b = est.evaluar(Circulo(xc, yc, yc - yt))
            mejor_f, mejor_b = _menor(mejor_f, fs_f), _menor(mejor_b, fs_b)
        mapa.append(FsCentro(xc, yc, mejor_f, mejor_b))
        if progreso is not None and not progreso((i + 1) / len(centros)):
            cancelada = True
            break

    if opciones.refinar and not cancelada:
        # Los dos círculos críticos se fijan antes de refinar; cada refinamiento puede mejorar a ambos métodos.
        for critico in (est.critico_f, est.critico_b):
            if critico is not None:
                _refinar(est, grilla, tangencias, critico.circulo)

    return ResultadoBusqueda(est.critico_f, est.critico_b, tuple(mapa), est.evaluados, est.validos,
                             dict(est.descartados), cancelada)


def _refinar(est: _Estado, grilla: GrillaCentros, tangencias: Tangencias, crit: Circulo) -> None:
    """Grilla fina alrededor de un círculo crítico: medio paso de la grilla original hacia cada lado.

    Si una dimensión tiene un solo punto (o un solo paso) no hay paso que repartir: se usa ±0.5 m con 3 puntos, para
    que la grilla fina quede centrada en el crítico.
    """
    sup = est.modelo.superficie
    nx, ny, pasos = grilla.nx, grilla.ny, tangencias.pasos
    dx = (grilla.x_max - grilla.x_min) / (nx - 1) / 2 if nx > 1 else 0.5
    dy = (grilla.y_max - grilla.y_min) / (ny - 1) / 2 if ny > 1 else 0.5
    dt = (tangencias.y_max - tangencias.y_min) / (pasos - 1) / 2 if pasos > 1 else 0.5
    xs = _reparto(max(sup.x_min, crit.xc - dx), min(sup.x_max, crit.xc + dx), nx if nx > 1 else 3)
    ys = _reparto(crit.yc - dy, crit.yc + dy, ny if ny > 1 else 3)
    yt_crit = crit.yc - crit.R
    for xc in xs:
        for yc in ys:
            for yt in _reparto(yt_crit - dt, yt_crit + dt, pasos if pasos > 1 else 3):
                if yt < yc:
                    est.evaluar(Circulo(xc, yc, yc - yt))


def grilla_propuesta(modelo: Modelo) -> tuple[GrillaCentros, Tangencias]:
    """Grilla de centros (15 x 15) y niveles de tangencia (15) propuestos a partir de la geometría del terreno.

    H es la altura del talud (al menos 0.1 L); la zona del talud son los x donde la superficie está entre
    y_bot + 0.05 H e y_top - 0.05 H. Los centros cubren la zona ampliada 0.5 H a cada lado y de 0.2 H a 1.5 H sobre
    la cresta; las tangencias van desde el fondo del talud (como máximo H por debajo) hasta 0.1 H bajo la cresta.
    """
    sup = modelo.superficie
    y_top = max(y for _, y in sup.puntos)
    y_bot = min(y for _, y in sup.puntos)
    largo = sup.x_max - sup.x_min
    H = max(y_top - y_bot, 0.1 * largo)

    muestras = list(sup.vertices_x()) + [sup.x_min + largo * i / 199 for i in range(200)]
    zona = [x for x in muestras if y_bot + 0.05 * H < sup.y_en(x) < y_top - 0.05 * H]
    if zona:
        x_a, x_b = min(zona), max(zona)
    else:
        x_a = x_b = (sup.x_min + sup.x_max) / 2

    grilla = GrillaCentros(max(sup.x_min, x_a - 0.5 * H), min(sup.x_max, x_b + 0.5 * H),
                           y_top + 0.2 * H, y_top + 1.5 * H, 15, 15)
    tangencias = Tangencias(max(modelo.y_fondo + 0.01 * H, y_bot - H), y_top - 0.1 * H, 15)
    return grilla, tangencias


def circulo_por_punto(xc: float, yc: float, x: float, y: float) -> Circulo:
    """Círculo con centro (xc, yc) que pasa por el punto (x, y). ValueError si el punto es el centro."""
    R = math.hypot(x - xc, y - yc)
    if not R > 0:
        raise ValueError("el punto no puede coincidir con el centro del círculo")
    return Circulo(xc, yc, R)
