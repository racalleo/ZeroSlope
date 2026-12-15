"""Proyectos y resultados de ejemplo para las pruebas de la memoria (se calculan una sola vez por sesión)."""

from functools import lru_cache

from taludes import calculo
from taludes.proyecto import Proyecto, proyecto_ejemplo

GRILLA = {"x_min": 5, "x_max": 25, "y_min": 14, "y_max": 24, "nx": 4, "ny": 4}
TANG = {"y_min": -6, "y_max": 4, "pasos": 4}
CIRCULO = {"xc": 15.0, "yc": 18.0, "R": 18.0}

SISMO = {
    "NEC": {"zona": "IV", "perfil": "D"},
    "NSR-10": {"aa": 0.25, "perfil": "D", "grupo_uso": "II", "material": "suelos"},
    "CE.020": {"kh": 0.15},
    "Personalizada": {"kh": 0.2, "fs_estatico": 1.5, "fs_pseudo": 1.1},
}


def proyecto_de(norma: str = "NEC", modo: str = "busqueda", cargas: bool = True, condicion: str = "permanente",
                variante: str = "clasica", kv: float = 0.0) -> Proyecto:
    p = proyecto_ejemplo()
    p.datos.update({"ubicacion": "Quito, Ecuador", "cliente": "Cliente de prueba", "calculista": "Ing. Prueba",
                    "fecha": "30/11/2026", "codigo": "P-001", "numero_memoria": "MC-001", "revisor": "Ing. Revisor",
                    "titulo_calculista": "Ing. Civil", "registro": "REG-123", "revision": "A", "plano": "E-101"})
    p.poner_norma(norma)
    p.condicion = condicion
    for k, v in SISMO[norma].items():
        p.poner_sismo_dato(k, v)
    if kv:
        p.poner_kv(kv)
    if cargas:
        p.agregar_carga_distribuida(1.0, 9.0, 5.0)
        p.agregar_carga_puntual(11.0, 20.0, 1.0)
    p.poner_analisis(grilla=GRILLA, tangencias=TANG, refinar=False, variante=variante,
                      metodos=["bishop", "fellenius"])
    if modo == "circulo":
        p.poner_analisis(modo="circulo", circulo=CIRCULO)
    return p


@lru_cache(maxsize=None)
def _resultado(norma, modo, cargas, condicion, variante, kv):
    return calculo.ejecutar(proyecto_de(norma, modo, cargas, condicion, variante, kv))


def resultado_de(norma: str = "NEC", modo: str = "busqueda", cargas: bool = True, condicion: str = "permanente",
                 variante: str = "clasica", kv: float = 0.0):
    return _resultado(norma, modo, cargas, condicion, variante, kv)
