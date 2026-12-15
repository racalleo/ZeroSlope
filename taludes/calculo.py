"""Capa de cálculo: del Proyecto a los resultados (estático y pseudo-estático, con verificación normativa). Sin Qt.

`configurar` valida y arma todo lo que necesita el motor; `ejecutar` hace dos pasadas (estática y pseudo-estática),
cada una con su propia búsqueda del círculo crítico, y verifica cada método contra el FS mínimo de la norma.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass

from .formato import a_numero
from .motor.analisis import METODOS, NOMBRES_METODOS, AnalisisCirculo, analizar_circulo
from .motor.busqueda import (GrillaCentros, OpcionesBusqueda, ResultadoBusqueda, Tangencias, buscar,
                             grilla_propuesta)
from .motor.metodos import Aviso
from .motor.modelo import Circulo, Modelo
from .motor.normas import NORMAS, CoeficienteSismico, FsMinimos, Verificacion, verificar
from .proyecto import Proyecto

CONDICIONES = (("estatico", "Estática"), ("pseudoestatico", "Pseudo-estática"))
METODOS_ANTIGUOS = ("bishop", "fellenius")      # lo que calculaban los archivos anteriores a Janbu, Spencer y M-P


@dataclass(frozen=True)
class Configuracion:
    """Todo lo que necesita `ejecutar`, ya validado."""

    modelo: Modelo
    norma: str
    condicion: str                       # "permanente" | "temporal"
    coeficiente: CoeficienteSismico
    minimos: FsMinimos
    kv: float
    modo: str                            # "busqueda" | "circulo"
    circulo: Circulo | None
    grilla: GrillaCentros | None
    tangencias: Tangencias | None
    n_dovelas: int
    variante: str
    profundidad_min: float
    peso_min: float
    refinar: bool
    metodos: tuple[str, ...] = METODOS_ANTIGUOS


@dataclass(frozen=True)
class ResultadoCondicion:
    nombre: str                                  # "estatico" | "pseudoestatico"
    kh: float
    kv: float
    minimo: float
    busqueda: ResultadoBusqueda | None           # modo búsqueda
    analisis: AnalisisCirculo | None             # modo círculo definido
    verificaciones: dict[str, Verificacion]      # solo los métodos elegidos

    @property
    def metodos(self) -> tuple[str, ...]:
        return tuple(self.verificaciones)

    @property
    def nombres_metodos(self) -> tuple[tuple[str, str], ...]:
        """(clave, nombre) de los métodos calculados, en el orden del registro."""
        return tuple((c, n) for c, n in METODOS if c in self.verificaciones)

    def critico(self, metodo: str) -> AnalisisCirculo | None:
        """Círculo crítico del método (o el círculo definido); None si el método no se calculó."""
        if self.busqueda is not None:
            return self.busqueda.critico(metodo)
        return self.analisis if metodo in self.verificaciones else None

    def verificacion(self, metodo: str) -> Verificacion:
        return self.verificaciones[metodo]

    @property
    def critico_fellenius(self) -> AnalisisCirculo | None:
        return self.critico("fellenius")

    @property
    def critico_bishop(self) -> AnalisisCirculo | None:
        return self.critico("bishop")

    @property
    def verificacion_fellenius(self) -> Verificacion | None:
        return self.verificaciones.get("fellenius")

    @property
    def verificacion_bishop(self) -> Verificacion | None:
        return self.verificaciones.get("bishop")

    @property
    def avisos(self) -> tuple[Aviso, ...]:
        """Avisos del motor: los de la búsqueda y los de los círculos críticos (sin repetir)."""
        vistos: list[Aviso] = []

        def agregar(lista) -> None:
            for a in lista:
                if a not in vistos:
                    vistos.append(a)

        if self.busqueda is not None:
            agregar(self.busqueda.avisos)
        for metodo in self.verificaciones:
            crit = self.critico(metodo)
            if crit is None:
                continue
            agregar(crit.discretizacion.avisos)
            res = crit.resultado(metodo)
            if res is not None:
                agregar(res.avisos)
        return tuple(vistos)


@dataclass(frozen=True)
class ResultadoCalculo:
    modelo: Modelo
    norma: str
    condicion: str
    coeficiente: CoeficienteSismico
    minimos: FsMinimos
    estatico: ResultadoCondicion
    pseudoestatico: ResultadoCondicion
    cancelado: bool
    avisos: tuple[str, ...]
    modo: str = "busqueda"
    n_dovelas: int = 30
    variante: str = "clasica"
    metodos: tuple[str, ...] = METODOS_ANTIGUOS

    @property
    def nombres_metodos(self) -> tuple[tuple[str, str], ...]:
        """(clave, nombre) de los métodos calculados, en el orden del registro."""
        return tuple((c, n) for c, n in METODOS if c in self.metodos)

    def condicion_de(self, nombre: str) -> ResultadoCondicion:
        return self.pseudoestatico if nombre == "pseudoestatico" else self.estatico


# ---------------------------------------------------------------------------------------------- configuración
def datos_de_norma(norma: str, datos: dict) -> dict:
    """Datos del proyecto listos para la norma: completa los defectos de cada campo y convierte los textos
    numéricos en números (ValueError en español si un texto no es un número)."""
    out: dict = {}
    for c in NORMAS[norma].campos():
        v = datos.get(c.clave)
        if v is None or (isinstance(v, str) and v.strip() == ""):
            v = c.defecto
        if v is None:
            continue
        out[c.clave] = a_numero(v, c.etiqueta) if c.tipo == "numero" else v
    return out


def grilla_efectiva(proyecto: Proyecto, modelo: Modelo | None = None) -> tuple[GrillaCentros, Tangencias]:
    """Grilla de centros y tangencias que se usan: las explícitas del proyecto o, si no hay, la propuesta automática."""
    a = proyecto.analisis
    if a["grilla"] is not None and a["tangencias"] is not None:
        return GrillaCentros(**a["grilla"]), Tangencias(**a["tangencias"])
    propuesta = grilla_propuesta(modelo if modelo is not None else proyecto.a_modelo())
    return (GrillaCentros(**a["grilla"]) if a["grilla"] is not None else propuesta[0],
            Tangencias(**a["tangencias"]) if a["tangencias"] is not None else propuesta[1])


def configurar(proyecto: Proyecto) -> Configuracion:
    """Valida el proyecto y arma la configuración del cálculo. ValueError en español si algo falta o es inválido."""
    problemas = proyecto.problemas()
    if problemas:
        raise ValueError("; ".join(problemas))
    modelo = proyecto.a_modelo()
    if proyecto.norma not in NORMAS:
        raise ValueError(f"norma desconocida: {proyecto.norma!r}")
    norma = NORMAS[proyecto.norma]
    datos = datos_de_norma(proyecto.norma, proyecto.sismo["datos"])
    coeficiente = norma.coeficiente_sismico(datos, proyecto.condicion)
    minimos = norma.fs_minimos(proyecto.condicion, datos)
    a = proyecto.analisis
    circulo = grilla = tangencias = None
    if a["modo"] == "circulo":
        if a["circulo"] is None:
            raise ValueError("falta definir el círculo (centro y radio) en la pestaña Análisis")
        circulo = Circulo(**a["circulo"])
    else:
        grilla, tangencias = grilla_efectiva(proyecto, modelo)
    return Configuracion(modelo, proyecto.norma, proyecto.condicion, coeficiente, minimos, proyecto.sismo["kv"],
                         a["modo"], circulo, grilla, tangencias, a["n_dovelas"], a["variante"],
                         a["profundidad_min"], a["peso_min"], a["refinar"], tuple(a["metodos"]))


# ---------------------------------------------------------------------------------------------- ejecución
def _verificar(fs: float | None, minimo: float) -> Verificacion:
    """`verificar` sin lanzar por un FS no positivo o infinito (el motor da ~1e15 en terreno plano)."""
    if fs is not None and (math.isnan(fs) or fs <= 0):
        fs = None
    elif fs is not None and math.isinf(fs):
        fs = 1e15
    return verificar(fs, minimo)


def _fs(a: AnalisisCirculo | None, metodo: str) -> float | None:
    if a is None:
        return None
    r = a.resultado(metodo)
    return r.fs if r is not None else None


def _condicion(nombre: str, cfg: Configuracion, kh: float, kv: float, minimo: float,
               busqueda: ResultadoBusqueda | None, analisis: AnalisisCirculo | None) -> ResultadoCondicion:
    vacia = ResultadoCondicion(nombre, kh, kv, minimo, busqueda, analisis,
                               {m: _verificar(None, minimo) for m in cfg.metodos})
    return ResultadoCondicion(nombre, kh, kv, minimo, busqueda, analisis,
                              {m: _verificar(_fs(vacia.critico(m), m), minimo) for m in cfg.metodos})


def _pasada(nombre: str, cfg: Configuracion, kh: float, kv: float, minimo: float,
            progreso: Callable[[float], bool]) -> ResultadoCondicion:
    if cfg.modo == "circulo":
        if not progreso(0.0):
            return _condicion(nombre, cfg, kh, kv, minimo, None, None)
        analisis = analizar_circulo(cfg.modelo, cfg.circulo, n=cfg.n_dovelas, kh=kh, kv=kv, variante=cfg.variante,
                                    metodos=cfg.metodos)
        progreso(1.0)
        return _condicion(nombre, cfg, kh, kv, minimo, None, analisis)
    opciones = OpcionesBusqueda(n_dovelas=cfg.n_dovelas, kh=kh, kv=kv, variante=cfg.variante,
                                profundidad_min=cfg.profundidad_min, peso_min=cfg.peso_min, refinar=cfg.refinar,
                                metodos=cfg.metodos)
    busqueda = buscar(cfg.modelo, cfg.grilla, cfg.tangencias, opciones, progreso)
    return _condicion(nombre, cfg, kh, kv, minimo, busqueda, None)


def _avisos_de_capa(estatico: ResultadoCondicion, pseudo: ResultadoCondicion, cfg: Configuracion,
                    cancelado: bool) -> tuple[str, ...]:
    textos: list[str] = []

    def agregar(t: str) -> None:
        if t not in textos:
            textos.append(t)

    if cancelado:
        agregar("El cálculo se canceló: los resultados están incompletos.")
    for cond, etiqueta in ((estatico, "Estática"), (pseudo, "Pseudo-estática")):
        for a in cond.avisos:
            agregar(f"{etiqueta}: {a.mensaje}")
        for metodo, nombre in ((c, NOMBRES_METODOS[c]) for c in cfg.metodos):
            crit = cond.critico(metodo)
            fs = _fs(crit, metodo)
            if crit is not None and not crit.discretizacion.valida:
                agregar(f"{etiqueta}: el círculo definido no es válido ({crit.discretizacion.motivo}).")
                break
            if fs is not None and fs >= 100.0:
                agregar(f"{etiqueta}, {nombre}: sin mecanismo de falla (FS mayor que 100); revise el terreno.")
        if cond.busqueda is not None and cond.busqueda.validos == 0 and not cancelado:
            agregar(f"{etiqueta}: ningún círculo de la búsqueda fue válido; revise la grilla y las tangencias.")
    return tuple(textos)


def ejecutar(proyecto: Proyecto, progreso: Callable[[float], bool] | None = None) -> ResultadoCalculo:
    """Calcula la condición estática (kh = 0) y la pseudo-estática (kh de la norma, kv del usuario).

    La estática ocupa la primera mitad del progreso y la pseudo-estática la segunda. Si `progreso` devuelve False
    se detiene y devuelve lo calculado con cancelado=True. ValueError en español si el proyecto no es válido.
    """
    cfg = configurar(proyecto)
    cancelado = False

    def tramo(a: float, b: float) -> Callable[[float], bool]:
        def f(frac: float) -> bool:
            nonlocal cancelado
            if cancelado:
                return False
            if progreso is not None and not progreso(a + (b - a) * min(max(frac, 0.0), 1.0)):
                cancelado = True
            return not cancelado
        return f

    estatico = _pasada("estatico", cfg, 0.0, 0.0, cfg.minimos.estatico, tramo(0.0, 0.5))
    if cancelado or (estatico.busqueda is not None and estatico.busqueda.cancelada):
        cancelado = True
        pseudo = _condicion("pseudoestatico", cfg, cfg.coeficiente.kh, cfg.kv, cfg.minimos.pseudoestatico, None, None)
    else:
        pseudo = _pasada("pseudoestatico", cfg, cfg.coeficiente.kh, cfg.kv, cfg.minimos.pseudoestatico,
                         tramo(0.5, 1.0))
        if pseudo.busqueda is not None and pseudo.busqueda.cancelada:
            cancelado = True
    return ResultadoCalculo(cfg.modelo, cfg.norma, cfg.condicion, cfg.coeficiente, cfg.minimos, estatico, pseudo,
                            cancelado, _avisos_de_capa(estatico, pseudo, cfg, cancelado), cfg.modo,
                            cfg.n_dovelas, cfg.variante, cfg.metodos)
