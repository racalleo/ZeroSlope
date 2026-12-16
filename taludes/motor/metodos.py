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
            | "normal_efectiva_negativa" | "sin_solucion" | "traccion_entre_dovelas" | "sin_equilibrio"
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
    normal: float | None = None      # N total en la base (tonf), solo Janbu, Spencer y Morgenstern-Price
    E: float | None = None           # fuerza normal entre dovelas en la cara del pie (tonf), compresión positiva
    X: float | None = None           # fuerza cortante entre dovelas en la cara del pie (tonf)


@dataclass(frozen=True)
class ResultadoFS:
    metodo: str
    fs: float | None
    suma_resistente: float
    suma_actuante: float
    iteraciones: int
    filas: tuple[FilaDovela, ...]
    avisos: tuple[Aviso, ...]
    lam: float | None = None               # λ de la función entre dovelas (Spencer, Morgenstern-Price)
    f0: float | None = None                # factor de corrección de Janbu
    fs_sin_corregir: float | None = None   # FS de Janbu simplificado, antes de multiplicar por f0


def fellenius(dovelas: Sequence[Dovela], R: float, *, variante: str = "clasica",
              kh: float = 0.0, kv: float = 0.0, M_externo: float = 0.0) -> ResultadoFS:
    """Método ordinario de Fellenius.

    variante "clasica":  N' = W'·cos α − u·Δl
    variante "hvorslev": N' = W'·cos α − u·Δl·cos² α   (la del informe de la PUCE)
    con W' = W·(1 − kv) + Q. El sismo horizontal kh·W actúa con brazo d; M_externo entra como M_externo / R.
    """
    if variante not in VARIANTES_FELLENIUS:
        raise ValueError(f"variante debe ser 'clasica' o 'hvorslev' (se recibió {variante!r})")
    _validar(dovelas, R, kh, kv, M_externo)

    filas, avisos = [], []
    for i, dv in enumerate(dovelas, start=1):
        a, p = math.radians(dv.alfa), math.radians(dv.phi)
        w = dv.W * (1.0 - kv) + dv.Q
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
    m_α = cos α + sin α · tan φ / FS,   W' = W·(1 − kv) + Q

    Se resuelve por punto fijo desde el FS de Fellenius (o fs_inicial), arrancando siempre por encima del límite
    FS_lim por debajo del cual algún m_α es ≤ 0. Si el punto fijo sale de ese rango o no converge en max_iter
    (por ejemplo, porque cae en un ciclo), se busca la menor raíz válida barriendo FS en (FS_lim, 1000] y
    refinando por bisección.
    """
    _validar(dovelas, R, kh, kv, M_externo)
    if not (math.isfinite(tol) and tol > 0):
        raise ValueError(f"tol debe ser un número mayor que 0 (se recibió {tol})")
    if isinstance(max_iter, bool) or not isinstance(max_iter, int) or max_iter < 1:
        raise ValueError(f"max_iter debe ser un entero mayor o igual que 1 (se recibió {max_iter})")
    if fs_inicial is not None and not (math.isfinite(fs_inicial) and fs_inicial > 0):
        raise ValueError(f"fs_inicial debe ser un número mayor que 0 (se recibió {fs_inicial})")
    metodo = "Bishop simplificado"

    datos = []  # (sin α, cos α, tan φ, numerador, actuante, sismo)
    avisos: list[Aviso] = []
    for i, dv in enumerate(dovelas, start=1):
        a, p = math.radians(dv.alfa), math.radians(dv.phi)
        w = dv.W * (1.0 - kv) + dv.Q
        tp = math.tan(p)
        b = dv.largo_base * math.cos(a)  # = b si Δl = b/cos α; respeta un Δl dado (Ec. D del informe)
        efectivo = w - dv.u * b
        if efectivo < 0 and dv.phi > 0:
            avisos.append(Aviso("normal_efectiva_negativa",
                                f"Dovela {i}: el peso efectivo W - u·b es negativo ({efectivo:.2f} tonf); la "
                                "presión de poros supera el peso. Revise el nivel freático.", i))
        datos.append((math.sin(a), math.cos(a), tp, dv.c * b + efectivo * tp, w * math.sin(a), _sismo(dv, kh, R)))
    den = sum(x[4] + x[5] for x in datos) + M_externo / R

    def filas_en(F: float | None) -> list[FilaDovela]:
        filas = []
        for i, (s, c, tp, num, act, sis) in enumerate(datos, start=1):
            m = None if F is None else c + s * tp / F
            filas.append(FilaDovela(numero=i, actuante=act, sismo=sis,
                                    resistente=num if m is None else num / m, m_alfa=m))
        return filas

    if den <= 0:
        return _resultado(metodo, filas_en(None), avisos, R, M_externo, iteraciones=0)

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

    iteraciones, convergio = 0, False
    while iteraciones < max_iter:
        nuevo = calcular(F)
        iteraciones += 1
        if nuevo <= fs_lim:
            break  # el punto fijo saldría de la zona válida
        if abs(nuevo - F) < tol:
            F, convergio = nuevo, True
            break
        F = nuevo

    if not convergio:
        F, extra, aviso = _menor_raiz(calcular, fs_lim, dovela_lim, tol)
        iteraciones += extra
        if aviso is not None:
            return _resultado_sin_fs(metodo, filas_en(None), avisos + [aviso], den, iteraciones)

    return _final(metodo, F, filas_en(F), avisos, R, M_externo, iteraciones)


FS_MAXIMO = 1000.0
PUNTOS_BARRIDO = 80


def _menor_raiz(calcular, fs_lim: float, dovela_lim: int | None, tol: float) -> tuple[float, int, Aviso | None]:
    """Menor raíz de g(F) = calcular(F) − F en (fs_lim, FS_MAXIMO].

    Barre F en una grilla geométrica, toma el primer cambio de signo de g y lo refina por bisección.
    Devuelve (FS, evaluaciones, aviso si no hay solución).
    """
    def g(F: float) -> float:
        return calcular(F) - F

    bajo = fs_lim * (1 + 1e-9) if fs_lim > 0 else 1e-3
    razon = (FS_MAXIMO / bajo) ** (1 / (PUNTOS_BARRIDO - 1))
    puntos = [bajo * razon ** k for k in range(PUNTOS_BARRIDO)]
    valores = [g(x) for x in puntos]
    n = len(puntos)
    for (x0, g0), (x1, g1) in zip(zip(puntos, valores), zip(puntos[1:], valores[1:])):
        if (g0 > 0) != (g1 > 0):
            positivo_abajo = g0 > 0
            while x1 - x0 > tol / 10 and n < PUNTOS_BARRIDO + 200:
                medio = (x0 + x1) / 2
                if (g(medio) > 0) == positivo_abajo:
                    x0 = medio
                else:
                    x1 = medio
                n += 1
            return (x0 + x1) / 2, n, None

    if valores[-1] > 0:
        return 0.0, n, Aviso("sin_solucion", f"El FS de Bishop es mayor que {FS_MAXIMO:.0f}; no se informa.")
    if dovela_lim is not None:
        return 0.0, n, Aviso("m_alfa_no_positivo",
                             f"Dovela {dovela_lim}: no existe un FS con todos los m_α positivos. La dovela del "
                             "pie es demasiado inclinada para este φ' o su resistencia es negativa; Bishop no es "
                             "aplicable a este círculo.", dovela_lim)
    return 0.0, n, Aviso("sin_solucion",
                         "No existe un FS positivo: la resistencia total es negativa. Revise la presión de poros y "
                         "los parámetros de los materiales.")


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


def _validar(dovelas: Sequence[Dovela], R: float, kh: float, kv: float, M_externo: float) -> None:
    if not dovelas:
        raise ValueError("la lista de dovelas está vacía")
    if not math.isfinite(M_externo):
        raise ValueError(f"M_externo debe ser un número finito (se recibió {M_externo})")
    if not (math.isfinite(R) and R > 0):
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
