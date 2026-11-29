"""Métodos de equilibrio límite sobre una lista de dovelas dada.

Todas las sumas se expresan como momentos divididos por el radio R (tonf por metro de profundidad), igual que las
tablas de la memoria. Fórmulas: docs/bases_de_calculo.md, secciones 3 a 6.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from .modelo import Dovela

VARIANTES_FELLENIUS = {"clasica": "Fellenius (clásica)", "hvorslev": "Fellenius (Hvorslev)"}


@dataclass(frozen=True)
class Aviso:
    """Advertencia sobre la fiabilidad del resultado.

    codigo: "m_alfa_bajo" | "m_alfa_no_positivo" | "sin_momento_actuante" | "sin_convergencia"
            | "normal_efectiva_negativa"
    """

    codigo: str
    mensaje: str
    dovela: int | None = None


@dataclass(frozen=True)
class FilaDovela:
    """Términos de una dovela (tonf, momentos divididos por R)."""

    numero: int
    actuante: float
    sismo: float
    resistente: float
    m_alfa: float | None = None


@dataclass(frozen=True)
class ResultadoFS:
    metodo: str
    fs: float | None
    suma_resistente: float
    suma_actuante: float
    iteraciones: int
    filas: tuple[FilaDovela, ...]
    avisos: tuple[Aviso, ...]


def fellenius(dovelas: Sequence[Dovela], R: float, *, variante: str = "clasica",
              kh: float = 0.0, kv: float = 0.0, M_externo: float = 0.0) -> ResultadoFS:
    """Método ordinario de Fellenius.

    variante "clasica":  N' = W'·cos α − u·Δl
    variante "hvorslev": N' = W'·cos α − u·Δl·cos² α   (la del informe de la PUCE)
    con W' = W·(1 − kv). El sismo horizontal kh·W actúa con brazo d; M_externo entra como M_externo / R.
    """
    if variante not in VARIANTES_FELLENIUS:
        raise ValueError(f"variante debe ser 'clasica' o 'hvorslev' (se recibió {variante!r})")
    _validar(dovelas, R, kh, kv)

    filas, avisos = [], []
    for i, dv in enumerate(dovelas, start=1):
        a, p = math.radians(dv.alfa), math.radians(dv.phi)
        w = dv.W * (1.0 - kv)
        dl = dv.largo_base
        presion = dv.u * dl * (math.cos(a) ** 2 if variante == "hvorslev" else 1.0)
        normal = w * math.cos(a) - presion
        if normal < 0 and dv.phi > 0:
            avisos.append(Aviso("normal_efectiva_negativa",
                                f"Dovela {i}: la normal efectiva es negativa ({normal:.2f} tonf); la presión de "
                                "poros supera la componente normal del peso. Revise el nivel freático.", i))
        filas.append(FilaDovela(numero=i, actuante=w * math.sin(a), sismo=_sismo(dv, kh, R),
                                resistente=dv.c * dl + normal * math.tan(p)))

    return _resultado(VARIANTES_FELLENIUS[variante], filas, avisos, R, M_externo, iteraciones=0)


def bishop(dovelas: Sequence[Dovela], R: float, *, kh: float = 0.0, kv: float = 0.0,
           M_externo: float = 0.0, fs_inicial: float | None = None,
           tol: float = 1e-4, max_iter: int = 100) -> ResultadoFS:
    """Bishop simplificado.

    FS = Σ[(c·b + (W' − u·b)·tan φ) / m_α] / (Σ W'·sin α + Σ kh·W·d/R + M_externo/R)
    m_α = cos α + sin α · tan φ / FS,   W' = W·(1 − kv)

    Se resuelve por punto fijo desde el FS de Fellenius (o fs_inicial), arrancando siempre por encima del límite
    FS_lim por debajo del cual algún m_α es ≤ 0. Si un iterado cae bajo ese límite se resuelve por bisección.
    """
    _validar(dovelas, R, kh, kv)
    if tol <= 0:
        raise ValueError(f"tol debe ser mayor que 0 (se recibió {tol})")
    if max_iter < 1:
        raise ValueError(f"max_iter debe ser al menos 1 (se recibió {max_iter})")
    metodo = "Bishop simplificado"

    datos = []  # (sin α, cos α, tan φ, numerador, actuante, sismo)
    for dv in dovelas:
        a, p = math.radians(dv.alfa), math.radians(dv.phi)
        w = dv.W * (1.0 - kv)
        tp = math.tan(p)
        b = dv.largo_base * math.cos(a)  # = b si Δl = b/cos α; respeta un Δl dado (Ec. D del informe)
        datos.append((math.sin(a), math.cos(a), tp, dv.c * b + (w - dv.u * b) * tp,
                      w * math.sin(a), _sismo(dv, kh, R)))
    den = sum(x[4] + x[5] for x in datos) + M_externo / R

    def filas_en(F: float | None) -> list[FilaDovela]:
        filas = []
        for i, (s, c, tp, num, act, sis) in enumerate(datos, start=1):
            m = None if F is None else c + s * tp / F
            filas.append(FilaDovela(numero=i, actuante=act, sismo=sis,
                                    resistente=num if m is None else num / m, m_alfa=m))
        return filas

    if den <= 0:
        return _resultado(metodo, filas_en(None), [], R, M_externo, iteraciones=0)

    def calcular(F: float) -> float:
        return sum(num / (c + s * tp / F) for s, c, tp, num, _, _ in datos) / den

    # Límite inferior: para FS > FS_lim todos los m_α son > 0.
    fs_lim, dovela_lim = 0.0, None
    for i, (s, c, tp, *_rest) in enumerate(datos, start=1):
        if s < 0 and tp > 0 and -s / c * tp > fs_lim:
            fs_lim, dovela_lim = -s / c * tp, i

    F = fs_inicial
    if F is None:
        F = fellenius(dovelas, R, kh=kh, kv=kv, M_externo=M_externo).fs
    if F is None or F <= 0:
        F = 1.0
    F = max(F, 1.05 * fs_lim)

    avisos: list[Aviso] = []
    iteraciones, convergio = 0, False
    while iteraciones < max_iter:
        nuevo = calcular(F)
        iteraciones += 1
        if nuevo <= fs_lim:
            break  # el punto fijo saldría de la zona válida: se resuelve por bisección
        if abs(nuevo - F) < tol:
            F, convergio = nuevo, True
            break
        F = nuevo
    else:
        avisos.append(Aviso("sin_convergencia",
                            f"Bishop no convergió en {max_iter} iteraciones; se informa el último valor "
                            f"(FS = {F:.4f}). Revise el resultado."))
        return _final(metodo, F, filas_en(F), avisos, R, M_externo, iteraciones)

    if not convergio:
        F, extra, aviso = _biseccion(calcular, fs_lim, dovela_lim, tol)
        iteraciones += extra
        if aviso is not None:
            return _resultado_sin_fs(metodo, filas_en(None), [aviso], den, iteraciones)

    return _final(metodo, F, filas_en(F), avisos, R, M_externo, iteraciones)


def _biseccion(calcular, fs_lim: float, dovela_lim: int | None, tol: float) -> tuple[float, int, Aviso | None]:
    """Resuelve calcular(F) = F en (fs_lim, alto]. Devuelve (FS, iteraciones, aviso si no hay solución)."""
    def g(F: float) -> float:
        return calcular(F) - F

    bajo = fs_lim * (1 + 1e-9) if fs_lim > 0 else 1e-9
    if g(bajo) < 0:
        if dovela_lim is not None:
            return 0.0, 0, Aviso("m_alfa_no_positivo",
                                 f"Dovela {dovela_lim}: no existe un FS con todos los m_α positivos. La dovela "
                                 "del pie es demasiado inclinada para este φ' o su resistencia es negativa; "
                                 "Bishop no es aplicable a este círculo.", dovela_lim)
        return 0.0, 0, Aviso("sin_convergencia",
                             "No existe un FS positivo: la resistencia total es negativa. Revise la presión de "
                             "poros y los parámetros de los materiales.")
    alto = max(2 * fs_lim, 5.0)
    while g(alto) > 0:
        if alto >= 1000:
            return 0.0, 0, Aviso("sin_convergencia", "El FS de Bishop es mayor que 1000; no se informa.")
        alto *= 2
    n = 0
    while alto - bajo > tol / 10 and n < 200:
        medio = (bajo + alto) / 2
        if g(medio) > 0:
            bajo = medio
        else:
            alto = medio
        n += 1
    return (bajo + alto) / 2, n, None


def _final(metodo: str, F: float, filas: list[FilaDovela], avisos: list[Aviso], R: float, M_externo: float,
           iteraciones: int) -> ResultadoFS:
    for f in filas:
        if f.m_alfa is not None and 0 < f.m_alfa < 0.2:
            avisos.append(Aviso("m_alfa_bajo",
                                f"Dovela {f.numero}: m_α = {f.m_alfa:.3f} < 0.2. Bishop es poco fiable con dovelas "
                                "del pie tan inclinadas; revise el círculo o compare con Fellenius.", f.numero))
    res = _resultado(metodo, filas, avisos, R, M_externo, iteraciones)
    return ResultadoFS(res.metodo, F, res.suma_resistente, res.suma_actuante, iteraciones, res.filas, res.avisos)


def _resultado_sin_fs(metodo: str, filas: list[FilaDovela], avisos: list[Aviso], den: float,
                      iteraciones: int) -> ResultadoFS:
    return ResultadoFS(metodo, None, sum(f.resistente for f in filas), den, iteraciones, tuple(filas),
                       tuple(avisos))


def _sismo(dv: Dovela, kh: float, R: float) -> float:
    return kh * dv.W * dv.d / R


def _validar(dovelas: Sequence[Dovela], R: float, kh: float, kv: float) -> None:
    if not dovelas:
        raise ValueError("la lista de dovelas está vacía")
    if R <= 0:
        raise ValueError(f"R debe ser mayor que 0 (se recibió {R})")
    if not 0 <= kh < 1:
        raise ValueError(f"kh debe estar entre 0 y 1 (se recibió {kh})")
    if not 0 <= kv < 1:
        raise ValueError(f"kv debe estar entre 0 y 1 (se recibió {kv})")


def _denominador(filas: Sequence[FilaDovela], R: float, M_externo: float) -> float:
    return sum(f.actuante + f.sismo for f in filas) + M_externo / R


def _aviso_sin_momento(denominador: float) -> Aviso:
    return Aviso("sin_momento_actuante",
                 f"El momento actuante total es {denominador:.2f} tonf (≤ 0): la masa no tiende a deslizar "
                 "en este círculo y el FS no está definido.")


def _resultado(metodo: str, filas: list[FilaDovela], avisos: list[Aviso], R: float, M_externo: float,
               iteraciones: int) -> ResultadoFS:
    actuante = _denominador(filas, R, M_externo)
    resistente = sum(f.resistente for f in filas)
    if actuante <= 0:
        return ResultadoFS(metodo, None, resistente, actuante, iteraciones, tuple(filas),
                           tuple(avisos) + (_aviso_sin_momento(actuante),))
    return ResultadoFS(metodo, resistente / actuante, resistente, actuante, iteraciones, tuple(filas), tuple(avisos))
