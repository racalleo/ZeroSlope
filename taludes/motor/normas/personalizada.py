"""Norma personalizada: todos los valores los define el usuario."""
from __future__ import annotations

from typing import Mapping

from .base import Campo, CoeficienteSismico, Cita, FsMinimos, Paso, leer_numero, validar_condicion

_CITA = Cita("Personalizada", "valor definido por el usuario")


class Personalizada:
    codigo = "Personalizada"
    nombre = "Personalizada (valores del usuario)"
    pais = "Cualquiera"

    def campos(self) -> tuple[Campo, ...]:
        return (
            Campo("kh", "Coeficiente sísmico kh", "numero", minimo=0.0, maximo=1.0, defecto=0.0),
            Campo("fs_estatico", "FS mínimo estático", "numero", minimo=1.0, defecto=1.5),
            Campo("fs_pseudo", "FS mínimo pseudo-estático", "numero", minimo=1.0, defecto=1.05),
        )

    def coeficiente_sismico(self, datos: Mapping[str, object], condicion: str) -> CoeficienteSismico:
        validar_condicion(condicion)
        kh = leer_numero(datos, "kh", "coeficiente sísmico kh", minimo=0.0, maximo=1.0, maximo_incluido=False)
        return CoeficienteSismico(kh, (Paso("kh definido por el usuario", "kh", kh, None),))

    def fs_minimos(self, condicion: str, datos: Mapping[str, object] | None = None) -> FsMinimos:
        validar_condicion(condicion)
        d = datos or {}
        est = leer_numero(d, "fs_estatico", "FS mínimo estático", minimo=1.0, minimo_incluido=False, defecto=1.5)
        pse = leer_numero(d, "fs_pseudo", "FS mínimo pseudo-estático", minimo=1.0, defecto=1.05)
        return FsMinimos(est, pse, (_CITA,))
