"""Búsqueda del círculo crítico: grilla de centros y radios definidos por niveles de tangencia.

Para cada centro (xc, yc) y cada nivel de tangencia y_t, el círculo tiene R = yc - y_t (tangente a la recta y = y_t).
El crítico y el mapa de FS se guardan por separado para cada método elegido (`OpcionesBusqueda.metodos`).
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field

from .analisis import METODOS_DEFECTO, NOMBRES_CORTOS, AnalisisCirculo, analizar_circulo, validar_metodos
from .metodos import Aviso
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
    metodos: tuple[str, ...] = METODOS_DEFECTO

    def __post_init__(self) -> None:
        object.__setattr__(self, "metodos", validar_metodos(self.metodos))


@dataclass(frozen=True)
class FsCentro:
    """Menor FS de cada método elegido entre los radios válidos de un centro (None si ninguno es válido)."""

    xc: float
    yc: float
    fs: dict[str, float | None]

    def valor(self, metodo: str) -> float | None:
        return self.fs.get(metodo)

    @property
    def fs_fellenius(self) -> float | None:
        return self.fs.get("fellenius")

    @property
    def fs_bishop(self) -> float | None:
        return self.fs.get("bishop")


@dataclass(frozen=True)
class ResultadoBusqueda:
    criticos: dict[str, AnalisisCirculo | None]   # un crítico por método elegido
    mapa: tuple[FsCentro, ...]          # de la grilla principal (no la refinada)
    evaluados: int                      # círculos analizados, incluidos los del refinamiento
    validos: int
    descartados: dict[str, int]         # motivo -> cantidad
    cancelada: bool
    avisos: tuple[Aviso, ...] = ()

    def critico(self, metodo: str) -> AnalisisCirculo | None:
        return self.criticos.get(metodo)

    @property
    def critico_fellenius(self) -> AnalisisCirculo | None:
        return self.criticos.get("fellenius")

    @property
    def critico_bishop(self) -> AnalisisCirculo | None:
        return self.criticos.get("bishop")


@dataclass
class _Estado:
    modelo: Modelo
    opciones: OpcionesBusqueda
    criticos: dict[str, AnalisisCirculo | None] = field(default_factory=dict)
    evaluados: int = 0
    validos: int = 0
    descartados: dict[str, int] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.criticos = {m: None for m in self.opciones.metodos}

    def descartar(self, motivo: str) -> None:
        self.descartados[motivo] = self.descartados.get(motivo, 0) + 1

    def evaluar(self, circulo: Circulo) -> dict[str, float | None]:
        """Analiza un círculo, aplica los filtros y actualiza los críticos. Devuelve el FS de cada método."""
        op, modelo = self.opciones, self.modelo
        self.evaluados += 1
        sin_fs: dict[str, float | None] = {m: None for m in op.metodos}
        a = analizar_circulo(modelo, circulo, n=op.n_dovelas, kh=op.kh, kv=op.kv, variante=op.variante,
                             metodos=op.metodos)
        d = a.discretizacion
        if not d.valida:
            self.descartar(d.motivo)
            return sin_fs
        sup, xc, yc, R = modelo.superficie, circulo.xc, circulo.yc, circulo.R
        profundidad = 0.0
        for x0, x1 in zip(d.bordes, d.bordes[1:]):
            xm = (x0 + x1) / 2
            y_base = yc - math.sqrt(max(R * R - (xm - xc) ** 2, 0.0))
            profundidad = max(profundidad, sup.y_en(xm) - y_base)
        if profundidad < op.profundidad_min:
            self.descartar("muy superficial")
            return sin_fs
        if sum(dv.W for dv in d.dovelas) < op.peso_min:
            self.descartar("peso menor al mínimo")
            return sin_fs
        self.validos += 1
        fs: dict[str, float | None] = {}
        for m in op.metodos:
            res = a.resultado(m)
            fs[m] = res.fs if res is not None else None
            if fs[m] is None:
                self.descartar(f"{NOMBRES_CORTOS[m]} sin solución")
            elif self.criticos[m] is None or fs[m] < self.criticos[m].resultado(m).fs:
                self.criticos[m] = a
        return fs


def _menor(a: float | None, b: float | None) -> float | None:
    if a is None:
        return b
    return a if b is None or a <= b else b


def _bordes_alcanzados(c: Circulo, grilla: GrillaCentros, tangencias: Tangencias) -> list[str]:
    """Bordes de la grilla principal sobre los que cae el círculo c."""
    def en(a: float, b: float) -> bool:
        return math.isclose(a, b, rel_tol=0.0, abs_tol=1e-9)
    bordes: list[str] = []
    if grilla.nx > 1:
        if en(c.xc, grilla.x_min):
            bordes.append("izquierdo")
        if en(c.xc, grilla.x_max):
            bordes.append("derecho")
    if grilla.ny > 1:
        if en(c.yc, grilla.y_max):
            bordes.append("superior")
        if en(c.yc, grilla.y_min):
            bordes.append("inferior")
    if tangencias.pasos > 1:
        yt = c.yc - c.R
        if en(yt, tangencias.y_min):
            bordes.append("tangencia más profunda")
        if en(yt, tangencias.y_max):
            bordes.append("tangencia más alta")
    return bordes


def _avisos_de_borde(criticos: dict[str, AnalisisCirculo | None], grilla: GrillaCentros,
                     tangencias: Tangencias) -> tuple[Aviso, ...]:
    avisos = []
    for metodo, critico in criticos.items():
        if critico is None:
            continue
        bordes = _bordes_alcanzados(critico.circulo, grilla, tangencias)
        if bordes:
            avisos.append(Aviso("critico_en_borde",
                                f"El círculo crítico de {NOMBRES_CORTOS[metodo]} está en el borde de la grilla "
                                f"({', '.join(bordes)}): conviene ampliar la grilla de centros o el rango de "
                                "tangencias y volver a buscar."))
    return tuple(avisos)


# Refinamiento: 5 x 5 centros y 5 niveles de tangencia por círculo crítico.
_N_REFINO = 5


def buscar(modelo: Modelo, grilla: GrillaCentros, tangencias: Tangencias,
           opciones: OpcionesBusqueda = OpcionesBusqueda(),
           progreso: Callable[[float], bool] | None = None) -> ResultadoBusqueda:
    """Busca el círculo de menor FS de cada método elegido.

    progreso(fraccion) se llama al terminar cada centro de la grilla principal y de la grilla fina del refinamiento;
    la fracción no decrece y la última llamada es 1.0. Si devuelve False la búsqueda se cancela y se devuelve lo mejor
    encontrado hasta ese momento. Los niveles con y_t >= yc se saltan sin contarse.

    Con refinamiento, la grilla principal ocupa la fracción n / (n + 2 * 25) (n = centros) y cada refinamiento 25
    pasos de lo que queda; si solo hay un refinamiento (críticos coincidentes o un solo método con solución) la
    barra avanza hasta 1.0 con los 25 pasos, y si no hay ninguno se llama una vez más con 1.0.
    """
    est = _Estado(modelo, opciones)
    centros = grilla.centros()
    niveles = tangencias.niveles()
    paso_refino = _N_REFINO * _N_REFINO
    peso_principal = (len(centros) / (len(centros) + len(opciones.metodos) * paso_refino)
                      if opciones.refinar else 1.0)
    mapa: list[FsCentro] = []
    cancelada = False
    for i, (xc, yc) in enumerate(centros):
        mejores: dict[str, float | None] = {m: None for m in opciones.metodos}
        for yt in niveles:
            if yt >= yc:
                continue
            fs = est.evaluar(Circulo(xc, yc, yc - yt))
            mejores = {m: _menor(mejores[m], fs[m]) for m in opciones.metodos}
        mapa.append(FsCentro(xc, yc, mejores))
        if progreso is not None and not progreso(peso_principal * (i + 1) / len(centros)):
            cancelada = True
            break

    avisos = _avisos_de_borde(est.criticos, grilla, tangencias)

    if opciones.refinar and not cancelada:
        # Los críticos se fijan antes de refinar; cada refinamiento puede mejorar a varios métodos. Los círculos
        # críticos iguales se refinan una sola vez.
        circulos: list[Circulo] = []
        for critico in tuple(est.criticos.values()):
            if critico is not None and critico.circulo not in circulos:
                circulos.append(critico.circulo)
        hechos = 0
        for circulo in circulos:
            for xc, yc, yts in _rejilla_fina(est, grilla, tangencias, circulo):
                for yt in yts:
                    if yt < yc:
                        est.evaluar(Circulo(xc, yc, yc - yt))
                hechos += 1
                if progreso is not None:
                    total = len(circulos) * paso_refino
                    fraccion = 1.0 if hechos == total else peso_principal + (1.0 - peso_principal) * hechos / total
                    if not progreso(fraccion):
                        cancelada = True
                        break
            if cancelada:
                break
        if not circulos and progreso is not None:
            progreso(1.0)

    return ResultadoBusqueda(dict(est.criticos), tuple(mapa), est.evaluados, est.validos,
                             dict(est.descartados), cancelada, avisos)


def _rejilla_fina(est: _Estado, grilla: GrillaCentros, tangencias: Tangencias, crit: Circulo):
    """Genera (xc, yc, niveles) de la grilla fina de 5 x 5 centros y 5 tangencias alrededor de un crítico.

    Abarca medio paso de la grilla original a cada lado (x recortado al rango del modelo). Si una dimensión tiene un
    solo punto (o un solo paso) no hay paso que repartir: se usa +-0.5 m.
    """
    sup = est.modelo.superficie
    nx, ny, pasos = grilla.nx, grilla.ny, tangencias.pasos
    dx = (grilla.x_max - grilla.x_min) / (nx - 1) / 2 if nx > 1 else 0.5
    dy = (grilla.y_max - grilla.y_min) / (ny - 1) / 2 if ny > 1 else 0.5
    dt = (tangencias.y_max - tangencias.y_min) / (pasos - 1) / 2 if pasos > 1 else 0.5
    xs = _reparto(max(sup.x_min, crit.xc - dx), min(sup.x_max, crit.xc + dx), _N_REFINO)
    ys = _reparto(crit.yc - dy, crit.yc + dy, _N_REFINO)
    yt_crit = crit.yc - crit.R
    niveles = _reparto(yt_crit - dt, yt_crit + dt, _N_REFINO)
    for xc in xs:
        for yc in ys:
            yield xc, yc, niveles


def grilla_propuesta(modelo: Modelo) -> tuple[GrillaCentros, Tangencias]:
    """Grilla de centros (15 x 15) y niveles de tangencia (15) propuestos a partir de la geometría del terreno.

    H es la altura del talud (al menos 0.1 L); la zona del talud son los x donde la superficie está entre
    y_bot + 0.05 H e y_top - 0.05 H. Los centros cubren la zona ampliada 0.5 H a cada lado y de 0.2 H a 1.5 H sobre
    la cresta. Las tangencias van desde max(y_fondo + margen, y_bot - H) hasta max(ese valor, y_top - 0.1 H). El
    margen sobre y_fondo es min(0.01 H, mitad de la distancia entre y_fondo y el pie), para que con un fondo muy
    cercano al pie los círculos tangentes al pie no queden fuera. Nunca falla con un modelo válido: si el rango se
    reduce a un solo nivel se usa un solo paso.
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
    distancia = y_bot - modelo.y_fondo
    margen = min(0.01 * H, distancia / 2) if distancia > 0 else 0.01 * H
    y_bajo = max(modelo.y_fondo + margen, y_bot - H)
    y_alto = max(y_bajo, y_top - 0.1 * H)
    return grilla, Tangencias(y_bajo, y_alto, 15 if y_alto > y_bajo else 1)


def circulo_por_punto(xc: float, yc: float, x: float, y: float) -> Circulo:
    """Círculo con centro (xc, yc) que pasa por el punto (x, y). ValueError si el punto es el centro."""
    R = math.hypot(x - xc, y - yc)
    if not R > 0:
        raise ValueError("el punto no puede coincidir con el centro del círculo")
    return Circulo(xc, yc, R)
