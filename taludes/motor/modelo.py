"""Datos de entrada del motor: la dovela y el modelo del talud.

Unidades MKS: m, tonf (por metro de profundidad), tonf/m², grados.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .geometria import TOL, Polilinea, cruces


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


@dataclass(frozen=True)
class Material:
    """Estrato de suelo: pesos unitarios (tonf/m³), cohesión c' (tonf/m²) y fricción φ' (grados)."""

    nombre: str
    gamma_nat: float
    gamma_sat: float
    c: float
    phi: float

    def __post_init__(self) -> None:
        for campo in ("gamma_nat", "gamma_sat", "c", "phi"):
            _exigir(math.isfinite(getattr(self, campo)), f"{campo} del material {self.nombre!r}",
                    "debe ser un número finito", getattr(self, campo))
        _exigir(self.gamma_nat > 0, f"gamma_nat del material {self.nombre!r}", "debe ser mayor que 0", self.gamma_nat)
        _exigir(self.gamma_sat > 0, f"gamma_sat del material {self.nombre!r}", "debe ser mayor que 0", self.gamma_sat)
        _exigir(self.c >= 0, f"c del material {self.nombre!r}", "no puede ser negativa", self.c)
        _exigir(0 <= self.phi < 90, f"phi del material {self.nombre!r}",
                "debe estar entre 0 y 90 grados (sin incluir 90)", self.phi)


@dataclass(frozen=True)
class CargaPuntual:
    """Carga vertical hacia abajo P (tonf/m) en x (m), multiplicada por su factor."""

    x: float
    P: float
    factor: float = 1.0

    def __post_init__(self) -> None:
        for campo in ("x", "P", "factor"):
            _exigir(math.isfinite(getattr(self, campo)), f"{campo} de la carga puntual",
                    "debe ser un número finito", getattr(self, campo))
        _exigir(self.P >= 0, "P de la carga puntual", "no puede ser negativa", self.P)
        _exigir(self.factor >= 0, "factor de la carga puntual", "no puede ser negativo", self.factor)


@dataclass(frozen=True)
class CargaDistribuida:
    """Carga vertical hacia abajo q (tonf/m²) entre x_ini y x_fin (m), multiplicada por su factor."""

    x_ini: float
    x_fin: float
    q: float
    factor: float = 1.0

    def __post_init__(self) -> None:
        for campo in ("x_ini", "x_fin", "q", "factor"):
            _exigir(math.isfinite(getattr(self, campo)), f"{campo} de la carga distribuida",
                    "debe ser un número finito", getattr(self, campo))
        _exigir(self.x_ini < self.x_fin, "x_ini de la carga distribuida", "debe ser menor que x_fin", self.x_ini)
        _exigir(self.q >= 0, "q de la carga distribuida", "no puede ser negativa", self.q)
        _exigir(self.factor >= 0, "factor de la carga distribuida", "no puede ser negativo", self.factor)


@dataclass(frozen=True)
class Circulo:
    """Superficie de falla circular: centro (xc, yc) y radio R (m)."""

    xc: float
    yc: float
    R: float

    def __post_init__(self) -> None:
        for campo in ("xc", "yc", "R"):
            _exigir(math.isfinite(getattr(self, campo)), campo, "debe ser un número finito", getattr(self, campo))
        _exigir(self.R > 0, "R", "debe ser mayor que 0", self.R)


@dataclass(frozen=True)
class Modelo:
    """Talud: superficie, contactos entre estratos (de arriba hacia abajo), nivel freático y cargas.

    Los contactos se recortan a la superficie: ĉ(x) = min(c(x), g(x)). Pueden coincidir con la superficie o entre
    sí, pero no cruzarse. Con n contactos hay n + 1 materiales.
    """

    superficie: Polilinea
    materiales: tuple[Material, ...]
    y_fondo: float
    contactos: tuple[Polilinea, ...] = ()
    nivel_freatico: Polilinea | None = None
    cargas_puntuales: tuple[CargaPuntual, ...] = ()
    cargas_distribuidas: tuple[CargaDistribuida, ...] = ()
    gamma_w: float = 1.0

    def __post_init__(self) -> None:
        for campo in ("materiales", "contactos", "cargas_puntuales", "cargas_distribuidas"):
            object.__setattr__(self, campo, tuple(getattr(self, campo)))
        sup = self.superficie
        _exigir(math.isfinite(self.y_fondo), "y_fondo", "debe ser un número finito", self.y_fondo)
        _exigir(math.isfinite(self.gamma_w) and self.gamma_w > 0, "gamma_w", "debe ser mayor que 0", self.gamma_w)
        if len(self.materiales) != len(self.contactos) + 1:
            raise ValueError(f"el número de materiales ({len(self.materiales)}) debe ser el de contactos más uno "
                             f"({len(self.contactos) + 1})")
        for i, c in enumerate(self.contactos, start=1):
            self._mismo_ancho(c, f"el contacto {i}")
        if self.nivel_freatico is not None:
            self._mismo_ancho(self.nivel_freatico, "el nivel freático")

        # Todas las funciones recortadas son lineales entre estos x: basta revisar en ellos.
        xs = set(sup.vertices_x())
        for c in self.contactos:
            xs.update(c.vertices_x())
            xs.update(cruces(c, sup, sup.x_min, sup.x_max))
        puntos = sorted(xs)
        for i in range(len(self.contactos) - 1):
            for x in puntos:
                if self.contacto_recortado(i, x) < self.contacto_recortado(i + 1, x) - TOL:
                    raise ValueError(f"el contacto {i + 1} y el contacto {i + 2} se cruzan cerca de x = {x:.3f}; "
                                     "deben ir de arriba hacia abajo sin cruzarse")
        minimo = min(y for _, y in sup.puntos)
        for i in range(len(self.contactos)):
            minimo = min(minimo, *(self.contacto_recortado(i, x) for x in puntos))
        if not self.y_fondo < minimo:
            raise ValueError(f"y_fondo = {self.y_fondo} debe quedar por debajo de la superficie y de los contactos "
                             f"(el punto más bajo está en y = {minimo})")

        for k, cp in enumerate(self.cargas_puntuales, start=1):
            if not sup.x_min <= cp.x <= sup.x_max:
                raise ValueError(f"la carga puntual {k} (x = {cp.x}) queda fuera del terreno "
                                 f"[{sup.x_min}, {sup.x_max}]")
        for k, cd in enumerate(self.cargas_distribuidas, start=1):
            if not (sup.x_min <= cd.x_ini and cd.x_fin <= sup.x_max):
                raise ValueError(f"la carga distribuida {k} ([{cd.x_ini}, {cd.x_fin}]) queda fuera del terreno "
                                 f"[{sup.x_min}, {sup.x_max}]")

    def _mismo_ancho(self, linea: Polilinea, nombre: str) -> None:
        sup = self.superficie
        if abs(linea.x_min - sup.x_min) > TOL or abs(linea.x_max - sup.x_max) > TOL:
            raise ValueError(f"{nombre} debe tener el mismo x_min y x_max que la superficie "
                             f"([{sup.x_min}, {sup.x_max}]); tiene [{linea.x_min}, {linea.x_max}]")

    def contacto_recortado(self, i: int, x: float) -> float:
        """ĉ_i(x) = min(contacto_i(x), superficie(x))."""
        return min(self.contactos[i].y_en(x), self.superficie.y_en(x))
