"""CE.020 (Perú): Estabilización de Suelos y Taludes, DS 017-2012-VIVIENDA. Valores de la sección 7b."""
from __future__ import annotations

from typing import Mapping

from .base import Campo, CoeficienteSismico, Cita, FsMinimos, Paso, leer_numero, validar_condicion

_CE = "CE.020 (DS 017-2012-VIVIENDA)"


class Ce020:
    codigo = "CE.020"
    nombre = "CE.020 Estabilización de Suelos y Taludes (Perú)"
    pais = "Perú"

    def campos(self) -> tuple[Campo, ...]:
        return (Campo("kh", "Coeficiente sísmico kh", "numero", minimo=0.0, maximo=1.0,
                      ayuda="obligatorio; criterio del profesional, para un sismo de 475 años de periodo de retorno"),)

    def coeficiente_sismico(self, datos: Mapping[str, object], condicion: str) -> CoeficienteSismico:
        validar_condicion(condicion)
        kh = leer_numero(datos, "kh", "coeficiente sísmico kh", minimo=0.0, maximo=1.0, maximo_incluido=False)
        return CoeficienteSismico(kh, (Paso(
            "kh definido por el profesional para un sismo de 475 años de periodo de retorno", "kh", kh, None),))

    def fs_minimos(self, condicion: str, datos: Mapping[str, object] | None = None) -> FsMinimos:
        validar_condicion(condicion)
        return FsMinimos(1.5, 1.25, (Cita(_CE, "art. 7.1.1"),))
