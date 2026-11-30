"""Tipos comunes de las normas y verificación de un FS contra su mínimo."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Mapping, Protocol

TOLERANCIA = 1e-9
CONDICIONES = ("permanente", "temporal")
MSG_PERFIL_F = "el perfil F requiere un estudio especial de respuesta de sitio"


@dataclass(frozen=True)
class Cita:
    norma: str
    referencia: str


@dataclass(frozen=True)
class Campo:
    clave: str
    etiqueta: str
    tipo: str  # "lista" | "numero"
    opciones: tuple[str, ...] = ()
    minimo: float | None = None
    maximo: float | None = None
    defecto: str | float | None = None
    unidad: str = ""
    ayuda: str = ""
    etiquetas: tuple[str, ...] = ()  # textos completos de cada opción (misma longitud que opciones)


@dataclass(frozen=True)
class Paso:
    descripcion: str
    formula: str
    valor: float
    cita: Cita | None  # None = dato del usuario


@dataclass(frozen=True)
class CoeficienteSismico:
    kh: float
    pasos: tuple[Paso, ...]


@dataclass(frozen=True)
class FsMinimos:
    estatico: float
    pseudoestatico: float
    citas: tuple[Cita, ...]


@dataclass(frozen=True)
class Verificacion:
    fs: float | None
    minimo: float
    cumple: bool
    margen: float | None  # fs/minimo - 1
    estado: str  # "inestable" | "no cumple" | "cumple" | "sin resultado"


class Norma(Protocol):
    codigo: str
    nombre: str
    pais: str

    def campos(self) -> tuple[Campo, ...]: ...

    def coeficiente_sismico(self, datos: Mapping[str, object], condicion: str) -> CoeficienteSismico: ...

    def fs_minimos(self, condicion: str, datos: Mapping[str, object] | None = None) -> FsMinimos: ...


def verificar(fs: float | None, minimo: float) -> Verificacion:
    if not math.isfinite(minimo) or minimo <= 0:
        raise ValueError(f"el FS mínimo debe ser un número finito mayor que 0; se recibió {minimo!r}")
    if fs is None:
        return Verificacion(None, minimo, False, None, "sin resultado")
    if not math.isfinite(fs) or fs <= 0:
        raise ValueError(f"el FS debe ser un número finito mayor que 0 (o None); se recibió {fs!r}")
    cumple = fs >= minimo - TOLERANCIA
    if fs < 1.0:
        estado = "inestable"
    else:
        estado = "cumple" if cumple else "no cumple"
    return Verificacion(fs, minimo, cumple, fs / minimo - 1.0, estado)


def validar_condicion(condicion: str) -> None:
    if condicion not in CONDICIONES:
        raise ValueError(f"la condición debe ser 'permanente' o 'temporal', no {condicion!r}")


def leer_lista(datos: Mapping[str, object], clave: str, opciones: tuple[str, ...], etiqueta: str) -> str:
    if clave not in datos or datos[clave] is None:
        raise ValueError(f"falta el campo '{clave}' ({etiqueta})")
    valor = datos[clave]
    if valor not in opciones:
        raise ValueError(f"el campo '{clave}' ({etiqueta}) debe ser uno de {', '.join(opciones)}; se recibió {valor!r}")
    return valor  # type: ignore[return-value]


def leer_numero(datos: Mapping[str, object], clave: str, etiqueta: str, minimo: float | None = None,
                maximo: float | None = None, defecto: float | None = None, minimo_incluido: bool = True,
                maximo_incluido: bool = True) -> float:
    valor = datos.get(clave)
    if valor is None:
        if defecto is None:
            raise ValueError(f"falta el campo '{clave}' ({etiqueta})")
        valor = defecto
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ValueError(f"el campo '{clave}' ({etiqueta}) debe ser un número")
    v = float(valor)
    if not math.isfinite(v):
        raise ValueError(f"el campo '{clave}' ({etiqueta}) debe ser un número finito")
    ok_min = minimo is None or (v >= minimo if minimo_incluido else v > minimo)
    ok_max = maximo is None or (v <= maximo if maximo_incluido else v < maximo)
    if not (ok_min and ok_max):
        lo = "-inf" if minimo is None else f"{minimo:g}"
        hi = "inf" if maximo is None else f"{maximo:g}"
        raise ValueError(f"el campo '{clave}' ({etiqueta}) está fuera de rango: {v:g} no está entre {lo} y {hi}")
    return v
