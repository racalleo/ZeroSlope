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
            Campo("kh", "Coeficiente sísmico kh", "numero", minimo=0.0, maximo=1.0,
                  ayuda="obligatorio"),
            Campo("fs_estatico", "FS mínimo estático", "numero", minimo=1.0, maximo=10.0,
                  ayuda="obligatorio"),
            Campo("fs_pseudo", "FS mínimo pseudo-estático", "numero", minimo=1.0, maximo=10.0,
                  ayuda="obligatorio"),
        )

    def coeficiente_sismico(self, datos: Mapping[str, object], condicion: str) -> CoeficienteSismico:
        validar_condicion(condicion)
        kh = leer_numero(datos, "kh", "coeficiente sísmico kh", minimo=0.0, maximo=1.0, maximo_incluido=False)
        return CoeficienteSismico(kh, (Paso("kh definido por el usuario", "kh", kh, None),))

    def fs_minimos(self, condicion: str, datos: Mapping[str, object] | None = None) -> FsMinimos:
        validar_condicion(condicion)
        d = datos or {}
        faltan = [c for c in ("fs_estatico", "fs_pseudo") if d.get(c) is None]
        if faltan:
            raise ValueError("en la norma Personalizada el usuario debe definir los FS mínimos; "
                             f"falta(n): {', '.join(faltan)}")
        est = leer_numero(d, "fs_estatico", "FS mínimo estático", minimo=1.0, maximo=10.0, minimo_incluido=False)
        pse = leer_numero(d, "fs_pseudo", "FS mínimo pseudo-estático", minimo=1.0, maximo=10.0)
        return FsMinimos(est, pse, (_CITA,))
