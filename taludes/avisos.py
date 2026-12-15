"""Avisos del cálculo para mostrar en pantalla (sin Qt): sin repetir, con nivel, y la ampliación de la grilla.

El motor y `calculo.ejecutar` entregan los avisos por condición (estática y pseudo-estática) y muchos coinciden;
aquí se unen los que dicen lo mismo en una sola línea ("(estática y pseudo-estática)") y se clasifican:
`info` (informativos, como el agua sobre el terreno) y `aviso` (los que conviene atender, como el crítico en el
borde de la grilla). El rojo de la interfaz queda solo para "no cumple" e "inestable".
"""

from __future__ import annotations

from dataclasses import dataclass

from .calculo import CONDICIONES
from .motor.busqueda import _bordes_alcanzados

SUGERENCIA_BORDE = "conviene ampliar la grilla de centros o el rango de tangencias y volver a buscar."
FACTOR_AMPLIACION = 0.30
CODIGOS_INFO = ("agua_sobre_terreno",)
NOMBRE_CORTO = {"estatico": "estática", "pseudoestatico": "pseudo-estática"}


@dataclass(frozen=True)
class AvisoMostrado:
    codigo: str
    texto: str
    condiciones: tuple[str, ...]          # claves de condición a las que aplica ("estatico", "pseudoestatico")
    nivel: str                            # "info" o "aviso"

    @property
    def etiqueta(self) -> str:
        if len(self.condiciones) >= 2:
            return "(estática y pseudo-estática)"
        if len(self.condiciones) == 1:
            return f"({NOMBRE_CORTO[self.condiciones[0]]})"
        return ""

    @property
    def linea(self) -> str:
        if not self.etiqueta:
            return self.texto
        return f"{self.texto.rstrip('.')} {self.etiqueta}."

    @property
    def ampliable(self) -> bool:
        return self.codigo == "critico_en_borde"


def _sin_sugerencia(texto: str) -> str:
    """Quita la sugerencia de ampliar la grilla (la interfaz la dice una sola vez para todos los avisos del borde)."""
    return texto.replace(": " + SUGERENCIA_BORDE, "")


def avisos_mostrados(resultado) -> list[AvisoMostrado]:
    """Avisos del resultado, deduplicados entre condiciones y en orden de aparición."""
    acumulado: dict[tuple[str, str, str], list[str]] = {}

    def agregar(codigo: str, texto: str, cond: str | None, nivel: str) -> None:
        clave = (codigo, texto, nivel)
        lista = acumulado.setdefault(clave, [])
        if cond is not None and cond not in lista:
            lista.append(cond)

    conocidos: set[str] = set()
    for cond_clave, cond_nombre in CONDICIONES:
        cond = resultado.condicion_de(cond_clave)
        for a in cond.avisos:
            conocidos.add(f"{cond_nombre}: {a.mensaje}")
            agregar(a.codigo, _sin_sugerencia(a.mensaje), cond_clave,
                    "info" if a.codigo in CODIGOS_INFO else "aviso")
    # avisos de la capa de cálculo (cancelado, círculo no válido, sin mecanismo...), con el nombre de la condición
    for texto in resultado.avisos:
        if texto in conocidos:
            continue
        cond_clave, resto = None, texto
        for clave, nombre in CONDICIONES:
            if texto.startswith(nombre + ":") or texto.startswith(nombre + ","):
                cond_clave = clave
                cabeza, _, resto = texto.partition(": ")
                if ", " in cabeza:
                    resto = f"{cabeza.split(', ', 1)[1]}: {resto}"
                break
        agregar("capa", resto, cond_clave, "aviso")
    return [AvisoMostrado(c, t, tuple(conds), n) for (c, t, n), conds in acumulado.items()]


# ------------------------------------------------------------------------------------ ampliar la grilla
def lados_alcanzados(resultado, grilla, tangencias) -> list[str]:
    """Bordes de la grilla y de las tangencias sobre los que cae algún círculo crítico (sin repetir)."""
    lados: list[str] = []
    for cond_clave, _ in CONDICIONES:
        cond = resultado.condicion_de(cond_clave)
        for met_clave, _n in cond.nombres_metodos:
            crit = cond.critico(met_clave)
            if crit is None:
                continue
            for lado in _bordes_alcanzados(crit.circulo, grilla, tangencias):
                if lado not in lados:
                    lados.append(lado)
    return lados


def ampliar(grilla: dict, tangencias: dict, lados: list[str], factor: float = FACTOR_AMPLIACION) -> tuple[dict, dict]:
    """Grilla y tangencias ampliadas `factor` (30 %) de su tamaño hacia cada lado alcanzado."""
    g, t = dict(grilla), dict(tangencias)
    ancho, alto = g["x_max"] - g["x_min"], g["y_max"] - g["y_min"]
    rango = t["y_max"] - t["y_min"]
    for lado in lados:
        if lado == "izquierdo":
            g["x_min"] -= factor * ancho
        elif lado == "derecho":
            g["x_max"] += factor * ancho
        elif lado == "superior":
            g["y_max"] += factor * alto
        elif lado == "inferior":
            g["y_min"] -= factor * alto
        elif lado == "tangencia más profunda":
            t["y_min"] -= factor * rango
        elif lado == "tangencia más alta":
            t["y_max"] += factor * rango
    return g, t


def ampliacion(resultado, proyecto) -> dict | None:
    """{"grilla", "tangencias", "lados"} para ampliar la búsqueda, o None si ningún crítico está en un borde."""
    from . import calculo
    if resultado.modo != "busqueda":
        return None
    grilla, tangencias = calculo.grilla_efectiva(proyecto)
    lados = lados_alcanzados(resultado, grilla, tangencias)
    if not lados:
        return None
    from dataclasses import asdict
    g, t = ampliar(asdict(grilla), asdict(tangencias), lados)
    return {"grilla": g, "tangencias": t, "lados": lados}
