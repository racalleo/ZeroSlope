"""Normas de verificación: datos que piden, kh paso a paso y FS mínimos con cita."""
from .base import (Campo, Cita, CoeficienteSismico, FsMinimos, Norma, Paso, Verificacion, verificar)
from .ce020 import Ce020
from .nec import Nec
from .nsr10 import Nsr10
from .personalizada import Personalizada

NORMAS: dict[str, Norma] = {
    "NEC": Nec(),
    "NSR-10": Nsr10(),
    "CE.020": Ce020(),
    "Personalizada": Personalizada(),
}

__all__ = ["Campo", "Cita", "CoeficienteSismico", "FsMinimos", "Norma", "NORMAS", "Paso", "Verificacion",
           "verificar"]
