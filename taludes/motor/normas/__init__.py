"""Normas de verificación: datos que piden, kh paso a paso y FS mínimos con cita."""
from .base import (Campo, Cita, CoeficienteSismico, FsMinimos, Norma, Paso, Verificacion, verificar)
from .nec import Nec

NORMAS: dict[str, Norma] = {
    "NEC": Nec(),
}

__all__ = ["Campo", "Cita", "CoeficienteSismico", "FsMinimos", "Norma", "NORMAS", "Paso", "Verificacion",
           "verificar"]
