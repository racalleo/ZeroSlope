"""Discretización de un círculo de falla en dovelas, con áreas exactas por estrato.

Algoritmo: docs/superpowers/plans/2026-11-30-fase2-geometria-dovelas.md, tarea 3. Dentro de cada dovela la
superficie, los contactos recortados, el nivel freático recortado y la cuerda de la base son rectas que no se cruzan,
así que las áreas (trapecios) y los momentos (Simpson) son exactos.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .geometria import cortes_circulo, cruces
from .metodos import Aviso
from .modelo import Circulo, Dovela, Modelo


@dataclass(frozen=True)
class Discretizacion:
    valida: bool
    motivo: str                       # "" si es válida
    dovelas: tuple[Dovela, ...]       # vacía si no es válida
    x_entrada: float | None
    x_salida: float | None
    sentido: int                      # +1: la masa queda a la derecha del centro; -1 al revés
    bordes: tuple[float, ...]         # x de los bordes de las dovelas (para dibujar)
    avisos: tuple[Aviso, ...] = ()    # p. ej. "agua_sobre_terreno"


def _invalida(motivo: str, x_e: float | None = None, x_s: float | None = None) -> Discretizacion:
    return Discretizacion(False, motivo, (), x_e, x_s, 1, ())


def _agua_sobre_terreno(modelo: Modelo, x_e: float, x_s: float) -> bool:
    nf, sup = modelo.nivel_freatico, modelo.superficie
    if nf is None:
        return False
    xs = {x_e, x_s, *(x for x in (*nf.vertices_x(), *sup.vertices_x()) if x_e < x < x_s)}
    return any(nf.y_en(x) > sup.y_en(x) + 1e-9 for x in xs)


def discretizar(modelo: Modelo, circulo: Circulo, n: int = 30) -> Discretizacion:
    """Corta el círculo en dovelas. Un círculo inválido devuelve valida=False y un motivo, nunca dovelas."""
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        raise ValueError(f"n debe ser un entero mayor o igual que 1 (se recibió {n!r})")
    xc, yc, R = circulo.xc, circulo.yc, circulo.R
    sup = modelo.superficie

    def y_arco(x: float) -> float:
        return yc - math.sqrt(max(R * R - (x - xc) ** 2, 0.0))

    # 1. Cortes con la superficie
    cortes = cortes_circulo(sup, xc, yc, R)
    if not cortes:
        return _invalida("el círculo no corta el terreno")
    if len(cortes) > 2:
        return _invalida("el círculo corta el terreno más de dos veces")
    if len(cortes) == 1:
        return _invalida("el círculo solo toca el terreno en un punto")
    (x_e, y_e), (x_s, y_s) = cortes
    if max(y_e, y_s) > yc + 1e-9:
        return _invalida("el círculo corta el terreno por encima de su centro", x_e, x_s)
    x_med = (x_e + x_s) / 2
    if y_arco(x_med) >= sup.y_en(x_med):
        return _invalida("el arco queda por encima del terreno", x_e, x_s)
    y_min = yc - R if x_e <= xc <= x_s else min(y_e, y_s)
    if y_min < modelo.y_fondo:
        return _invalida("el círculo sale por el fondo del modelo", x_e, x_s)

    # 2. Bordes
    ancho = x_s - x_e
    tol = 1e-6 * ancho
    contactos, nf = modelo.contactos, modelo.nivel_freatico
    lineas = list(contactos) + ([nf] if nf is not None else [])
    obligados: list[float] = []
    for p in (sup, *lineas):
        obligados.extend(p.vertices_x())
        obligados.extend(x for x, y in cortes_circulo(p, xc, yc, R) if y <= yc + 1e-9)
    for p in lineas:
        obligados.extend(cruces(p, sup, x_e, x_s))
    if nf is not None:
        for c in contactos:
            obligados.extend(cruces(nf, c, x_e, x_s))
    for cd in modelo.cargas_distribuidas:
        obligados.extend((cd.x_ini, cd.x_fin))
    for cp in modelo.cargas_puntuales:
        obligados.append(cp.x)
    interior: list[float] = []
    for x in sorted(obligados):
        if x_e + tol < x < x_s - tol and (not interior or x - interior[-1] > tol):
            interior.append(x)
    for k in range(1, n):
        x = x_e + ancho * k / n
        if all(abs(x - b) > tol for b in interior):
            interior.append(x)
    interior.sort()
    bordes = [x_e, *interior, x_s]

    # 3-5. Cada dovela
    gammas = [(m.gamma_nat, m.gamma_sat) for m in modelo.materiales]
    n_mat = len(modelo.materiales)
    gw = modelo.gamma_w

    def g_rec(i: int, x: float) -> float:
        return modelo.contacto_recortado(i, x)

    def nf_rec(x: float) -> float:
        return min(nf.y_en(x), sup.y_en(x))

    datos = []   # (W, x_cg, y_cg, Q_xm, dovela_sin_q)
    for x0, x1 in zip(bordes, bordes[1:]):
        b = x1 - x0
        yb0, yb1 = y_arco(x0), y_arco(x1)
        theta = math.atan2(yb1 - yb0, b)

        # Funciones lineales en [x0, x1]: valores en los extremos
        def ext(f):
            return (f(x0), f(x1))
        top = [ext(sup.y_en)] + [ext(lambda x, i=i: g_rec(i, x)) for i in range(len(contactos))]
        yb = (yb0, yb1)
        n_ext = ext(nf_rec) if nf is not None else None
        todas = [*top, yb] + ([n_ext] if n_ext is not None else [])

        cortes_x = {x0, x1}
        for i in range(len(todas)):
            for j in range(i + 1, len(todas)):
                d0 = todas[i][0] - todas[j][0]
                d1 = todas[i][1] - todas[j][1]
                if (d0 < 0 < d1) or (d0 > 0 > d1):
                    cortes_x.add(x0 + b * d0 / (d0 - d1))
        cortes_x = sorted(cortes_x)

        def en(par, x):
            return par[0] + (par[1] - par[0]) * (x - x0) / b

        W = mx = my = 0.0
        for a, c in zip(cortes_x, cortes_x[1:]):
            if c - a <= 0:
                continue
            m_ = (a + c) / 2
            for k in range(n_mat):
                def limites(x, k=k):
                    arriba = en(top[k], x)
                    abajo = max(en(top[k + 1], x), en(yb, x)) if k < n_mat - 1 else en(yb, x)
                    if arriba <= abajo:
                        return abajo, abajo, abajo
                    if n_ext is None:
                        return abajo, arriba, arriba          # todo natural
                    s = min(arriba, max(abajo, en(n_ext, x)))
                    return abajo, s, arriba                   # sat entre abajo y s, nat entre s y arriba
                for tipo, gam in ((0, gammas[k][1]), (1, gammas[k][0])):
                    def tramo(x, tipo=tipo):
                        lo, s, hi = limites(x)
                        return (lo, s) if tipo == 0 else (s, hi)
                    f_area = lambda x: (lambda p: p[1] - p[0])(tramo(x))
                    f_mx = lambda x: x * f_area(x)
                    f_my = lambda x: (lambda p: (p[1] ** 2 - p[0] ** 2) / 2)(tramo(x))
                    h = c - a
                    simpson = lambda f: h / 6 * (f(a) + 4 * f(m_) + f(c))
                    W += gam * simpson(f_area)
                    mx += gam * simpson(f_mx)
                    my += gam * simpson(f_my)
        xm = (x0 + x1) / 2
        if W > 0:
            x_cg, y_cg = mx / W, my / W
        else:
            x_cg, y_cg = xm, (sup.y_en(xm) + (yb0 + yb1) / 2) / 2
        datos.append((x0, x1, W, x_cg, y_cg, theta, yb0, yb1))

    # 5. Base: material y presión de poros
    base = []
    for x0, x1, W, x_cg, y_cg, theta, yb0, yb1 in datos:
        xm, ym = (x0 + x1) / 2, (yb0 + yb1) / 2
        k_mat = n_mat - 1
        for k in range(len(contactos)):
            if g_rec(k, xm) <= ym + 1e-9:
                k_mat = k
                break
        mat = modelo.materiales[k_mat]
        u = gw * max(0.0, nf_rec(xm) - ym) if nf is not None else 0.0
        base.append((mat.c, mat.phi, u))

    # 6. Cargas
    Q = [0.0] * len(datos)
    for cp in modelo.cargas_puntuales:
        if not (x_e - tol <= cp.x <= x_s + tol):
            continue
        # La x de la carga es siempre un borde. Se reparte entre las dos dovelas vecinas en proporción inversa a la
        # distancia a sus puntos medios: así el momento de la carga respecto al centro es el exacto, P·(x − xc).
        # En los extremos de la masa va entera a la dovela del extremo.
        P = cp.P * cp.factor
        derecha = len(datos) - 1
        for i, (x0, x1, *_r) in enumerate(datos):
            if x0 - tol <= cp.x < x1 - tol:
                derecha = i
                break
        x0_d = datos[derecha][0]
        if derecha > 0 and abs(cp.x - x0_d) <= tol:
            b_izq = datos[derecha - 1][1] - datos[derecha - 1][0]
            b_der = datos[derecha][1] - x0_d
            Q[derecha - 1] += P * b_der / (b_izq + b_der)
            Q[derecha] += P * b_izq / (b_izq + b_der)
        else:
            Q[derecha] += P
    for cd in modelo.cargas_distribuidas:
        for i, (x0, x1, *_r) in enumerate(datos):
            solape = min(x1, cd.x_fin) - max(x0, cd.x_ini)
            if solape > 0:
                Q[i] += cd.q * cd.factor * solape

    # 7. Sentido y dovelas
    momento = sum(W * (x_cg - xc) for _, _, W, x_cg, *_r in datos)
    momento += sum(q * ((x0 + x1) / 2 - xc) for q, (x0, x1, *_r) in zip(Q, datos))
    s = 1 if momento >= 0 else -1
    dovelas = []
    for (x0, x1, W, x_cg, y_cg, theta, *_r), (c, phi, u), q in zip(datos, base, Q):
        dovelas.append(Dovela(b=x1 - x0, alfa=math.degrees(s * theta), W=W, c=c, phi=phi, u=u, d=yc - y_cg, Q=q))
    avisos = ()
    if _agua_sobre_terreno(modelo, x_e, x_s):
        avisos = (Aviso("agua_sobre_terreno",
                        "El nivel freático queda sobre el terreno dentro de la masa deslizante. Se recorta a la "
                        "superficie: no se considera el peso ni el empuje del agua embalsada, y el FS puede diferir "
                        "del de otros programas."),)
    return Discretizacion(True, "", tuple(dovelas), x_e, x_s, s, tuple(bordes), avisos)
