"""NEC (Ecuador): NEC-SE-GC y NEC-SE-DS 2015. Valores de docs/bases_de_calculo.md, sección 7b."""
from __future__ import annotations

from typing import Mapping

from .base import (Campo, CoeficienteSismico, Cita, FsMinimos, MSG_PERFIL_F, Paso, leer_lista, leer_numero,
                   validar_condicion)

_GC = "NEC-SE-GC 2015"
_DS = "NEC-SE-DS 2015"
ZONAS = ("I", "II", "III", "IV", "V", "VI")
PERFILES = ("A", "B", "C", "D", "E", "F")

# NEC-SE-DS 3.1.1, Tabla 1 (zona VI: Z >= 0.50, valor por población en la Tabla 19)
Z_ZONA = {"I": 0.15, "II": 0.25, "III": 0.30, "IV": 0.35, "V": 0.40, "VI": 0.50}
# NEC-SE-DS 3.2.2, Tabla 3: Fa por perfil, columnas en el orden de ZONAS
FA = {
    "A": (0.9, 0.9, 0.9, 0.9, 0.9, 0.9),
    "B": (1.0, 1.0, 1.0, 1.0, 1.0, 1.0),
    "C": (1.4, 1.3, 1.25, 1.23, 1.2, 1.18),
    "D": (1.6, 1.4, 1.3, 1.25, 1.2, 1.12),
    "E": (1.8, 1.4, 1.25, 1.1, 1.0, 0.85),
}


class Nec:
    codigo = "NEC"
    nombre = "NEC-SE-GC / NEC-SE-DS (Ecuador, 2015)"
    pais = "Ecuador"

    def campos(self) -> tuple[Campo, ...]:
        return (
            Campo("zona", "Zona sísmica", "lista", opciones=ZONAS, defecto="VI"),
            Campo("z_vi", "Z de la zona VI", "numero", minimo=0.50, maximo=1.0, defecto=0.50,
                  ayuda="valor de la Tabla 19 para la población"),
            Campo("perfil", "Perfil de suelo", "lista", opciones=PERFILES, defecto="D"),
        )

    def coeficiente_sismico(self, datos: Mapping[str, object], condicion: str) -> CoeficienteSismico:
        validar_condicion(condicion)
        zona = leer_lista(datos, "zona", ZONAS, "zona sísmica")
        perfil = leer_lista(datos, "perfil", PERFILES, "perfil de suelo")
        if perfil == "F":
            raise ValueError(MSG_PERFIL_F)
        if zona == "VI":
            z = leer_numero(datos, "z_vi", "Z de la zona VI", minimo=0.50, maximo=1.0, defecto=0.50)
            cita_z = Cita(_DS, "3.1.1, Tabla 1 (zona VI, Z >= 0.50; valor por población en la Tabla 19)")
        else:
            z = Z_ZONA[zona]
            cita_z = Cita(_DS, "3.1.1, Tabla 1")
        fa = FA[perfil][ZONAS.index(zona)]
        a_max = z * fa
        kh = 0.6 * a_max
        pasos = [
            Paso(f"Factor de zona Z (zona {zona})", "Z", z, cita_z),
            Paso(f"Coeficiente de sitio Fa (perfil {perfil})", "Fa", fa, Cita(_DS, "3.2.2, Tabla 3")),
            Paso("Aceleración máxima", "a_max = Z·Fa", a_max, Cita(_GC, "Tabla 4, nota (*)")),
            Paso("Coeficiente sísmico horizontal", "kh = 0.6·a_max", kh, Cita(_GC, "Tabla 4, nota (*)")),
        ]
        if condicion == "temporal":
            kh = kh * 0.5
            pasos.append(Paso("Condición temporal: 50 % del sismo de diseño", "kh = 0.5·kh", kh,
                              Cita(_GC, "Tabla 5, \"50 % de Diseño\"")))
        return CoeficienteSismico(kh, tuple(pasos))

    def fs_minimos(self, condicion: str, datos: Mapping[str, object] | None = None) -> FsMinimos:
        validar_condicion(condicion)
        if condicion == "permanente":
            return FsMinimos(1.50, 1.05, (Cita(_GC, "Tabla 5, permanente o de larga duración (> 6 meses)"),))
        return FsMinimos(1.30, 1.00, (
            Cita(_GC, "Tabla 5, temporal o de corta duración (< 6 meses)"),
            Cita(_GC, "Tabla 4 (1.25); se adopta el más exigente"),
        ))
