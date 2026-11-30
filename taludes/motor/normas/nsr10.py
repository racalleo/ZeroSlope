"""NSR-10 (Colombia): Títulos A y H. Valores de docs/bases_de_calculo.md, sección 7b."""
from __future__ import annotations

from typing import Mapping

from .base import (Campo, CoeficienteSismico, Cita, FsMinimos, MSG_PERFIL_F, Paso, leer_lista, leer_numero,
                   validar_condicion)

_A = "NSR-10 Título A"
_H = "NSR-10 Título H"
PERFILES = ("A", "B", "C", "D", "E", "F")
GRUPOS = ("I", "II", "III", "IV")

# Tabla A.2.4-3: Fa por perfil para Aa = 0.1 (o menos), 0.2, 0.3, 0.4 y 0.5 (o más)
_AA_NODOS = (0.1, 0.2, 0.3, 0.4, 0.5)
FA = {
    "A": (0.8, 0.8, 0.8, 0.8, 0.8),
    "B": (1.0, 1.0, 1.0, 1.0, 1.0),
    "C": (1.2, 1.2, 1.1, 1.0, 1.0),
    "D": (1.6, 1.4, 1.2, 1.1, 1.0),
    "E": (2.5, 1.7, 1.2, 0.9, 0.9),
}
# Tabla A.2.5-1: coeficiente de importancia por grupo de uso
IMPORTANCIA = {"I": 1.00, "II": 1.10, "III": 1.25, "IV": 1.50}

# Tabla H.5.2-1: K_ST/a_max mínimo por material. Las filas 3 y 4 se llaman igual en la tabla y se distinguen
# por el análisis de amplificación.
MATERIALES = {
    "suelos": 0.80,
    "roca": 1.00,
    "amplificacion_1d": 0.67,
    "amplificacion_2d": 0.50,
}
ETIQUETAS_MATERIAL = {
    "suelos": "Suelos, enrocados y macizos rocosos muy fracturados (RQD < 50%)",
    "roca": "Macizos rocosos (RQD > 50%)",
    "amplificacion_1d": "Todos los materiales térreos, con amplificación 1D en dos columnas",
    "amplificacion_2d": "Todos los materiales térreos, con amplificación 2D",
}


def interpolar_fa(perfil: str, aa: float) -> float:
    """Fa de la Tabla A.2.4-3; interpolación lineal según A.2.4.5.5 y valor de la columna en los extremos."""
    fila = FA[perfil]
    if aa <= _AA_NODOS[0]:
        return fila[0]
    if aa >= _AA_NODOS[-1]:
        return fila[-1]
    for i in range(len(_AA_NODOS) - 1):
        a0, a1 = _AA_NODOS[i], _AA_NODOS[i + 1]
        if a0 <= aa <= a1:
            return fila[i] + (fila[i + 1] - fila[i]) * (aa - a0) / (a1 - a0)
    raise AssertionError("inalcanzable")


class Nsr10:
    codigo = "NSR-10"
    nombre = "NSR-10 Títulos A y H (Colombia)"
    pais = "Colombia"

    def campos(self) -> tuple[Campo, ...]:
        return (
            Campo("aa", "Aceleración pico efectiva Aa", "numero", minimo=0.05, maximo=0.50, defecto=0.25,
                  ayuda="Apéndice A-4 o mapa A.2.3-2"),
            Campo("perfil", "Perfil de suelo", "lista", opciones=PERFILES, defecto="D"),
            Campo("grupo_uso", "Grupo de uso", "lista", opciones=GRUPOS, defecto="I"),
            Campo("material", "Material (Tabla H.5.2-1)", "lista", opciones=tuple(MATERIALES),
                  etiquetas=tuple(ETIQUETAS_MATERIAL[k] for k in MATERIALES), defecto="suelos"),
            Campo("relacion", "Relación K_ST/a_max", "numero", minimo=min(MATERIALES.values()), maximo=1.0,
                  ayuda="opcional; por defecto el mínimo de la fila del material elegido"),
        )

    def coeficiente_sismico(self, datos: Mapping[str, object], condicion: str) -> CoeficienteSismico:
        validar_condicion(condicion)
        aa = leer_numero(datos, "aa", "aceleración pico efectiva Aa", minimo=0.05, maximo=0.50)
        perfil = leer_lista(datos, "perfil", PERFILES, "perfil de suelo")
        if perfil == "F":
            raise ValueError(MSG_PERFIL_F)
        grupo = leer_lista(datos, "grupo_uso", GRUPOS, "grupo de uso")
        material = leer_lista(datos, "material", tuple(MATERIALES), "material de la Tabla H.5.2-1")
        minimo = MATERIALES[material]
        relacion = leer_numero(datos, "relacion", "relación K_ST/a_max", minimo=minimo, maximo=1.0, defecto=minimo)
        de_tabla = relacion <= minimo

        fa = interpolar_fa(perfil, aa)
        imp = IMPORTANCIA[grupo]
        a_max = aa * fa * imp
        k_st = relacion * a_max
        pasos = [
            Paso("Aceleración Aa", "Aa", aa, None),
            Paso(f"Coeficiente de sitio Fa (perfil {perfil}, interpolado)", "Fa", fa,
                 Cita(_A, "Tabla A.2.4-3 y A.2.4.5.5")),
            Paso(f"Coeficiente de importancia I (grupo {grupo})", "I", imp, Cita(_A, "Tabla A.2.5-1")),
            Paso("Aceleración máxima (espectro en T = 0)", "a_max = Aa·Fa·I", a_max,
                 Cita(_A, "Figura A.2.6-1 (Sa en T = 0) y H.5.2.5")),
            Paso(f"Relación K_ST/a_max, material: {ETIQUETAS_MATERIAL[material]}" + (
                     f" (mínimo de la tabla {minimo:g})" if de_tabla
                     else f" (dato del usuario, superior al mínimo de la tabla {minimo:g})"),
                 "K_ST/a_max", relacion, Cita(_H, "Tabla H.5.2-1") if de_tabla else None),
            Paso("Coeficiente sísmico K_ST", "K_ST = (K_ST/a_max)·a_max", k_st,
                 Cita(_H, "H.5.2.5, Tabla H.5.2-1")),
        ]
        if condicion == "temporal":
            k_st = k_st * 0.5
            pasos.append(Paso("Construcción: 50 % de los parámetros de diseño", "K_ST = 0.5·K_ST", k_st,
                              Cita(_H, "Tabla H.2.4-1, nota (*)")))
        return CoeficienteSismico(k_st, tuple(pasos))

    def fs_minimos(self, condicion: str, datos: Mapping[str, object] | None = None) -> FsMinimos:
        validar_condicion(condicion)
        cita = Cita(_H, "Tabla H.2.4-1, " + ("diseño" if condicion == "permanente" else "construcción"))
        if condicion == "permanente":
            return FsMinimos(1.50, 1.05, (cita,))
        return FsMinimos(1.25, 1.00, (cita,))
