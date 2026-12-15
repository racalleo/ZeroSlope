"""Métodos de equilibrio límite con fuerzas entre dovelas: Janbu, Spencer y Morgenstern-Price.

Formulación general de equilibrio límite (Fredlund y Krahn 1977; Krahn 2002), docs/bases_de_calculo.md, sección 4b.
Las dovelas se ordenan de la cabeza al pie. Para la dovela i (E_{i-1}, X_{i-1} en la cara de la cabeza, E_i, X_i en
la del pie; E positiva en compresión; E_0 = X_0 = X_n = 0):

    N_i = [W'_i + X_{i-1} - X_i - (c'Δl - uΔl·tan φ')·sin α / F] / m_α,   m_α = cos α + sin α·tan φ' / F
    S_i = c'Δl + (N_i - uΔl)·tan φ'                                       (resistencia disponible)
    E_i = E_{i-1} + N_i·sin α - S_i/F·cos α + kh·W_i,                     X_i = λ·f(x_i)·E_i

Como X_i depende de E_i y E_i de X_i, cada dovela se resuelve en forma cerrada (sin iterar X): es la misma ecuación
que iterar X hasta converger, resuelta exactamente. Fm es el FS por momentos respecto del centro y Ff el FS por
fuerzas horizontales; el λ de la solución hace Fm = Ff. Con λ = 0: Fm = Bishop y Ff = Janbu simplificado.
Sin convergencia nunca se informa un FS (fs = None y un aviso).
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence

from .metodos import Aviso, FilaDovela, ResultadoFS, _sismo, _validar
from .modelo import Dovela

TOL_F = 1e-9                # tolerancia de cada FS (Fm y Ff) en su iteración
NEWTON_TOL = 1e-11        # residuo de Newton (Fm - F, Ff - F) relativo a F
TOL_LAMBDA = 1e-9           # |Fm - Ff| aceptado en la solución
LAMBDA_MAXIMO = 1.5         # el barrido de λ llega hasta ± este valor
LAMBDA_PUNTOS = 31
FS_MAXIMO = 1000.0
PUNTOS_BARRIDO = 80
TRACCION_APRECIABLE = 0.02  # E < -2 % del peso total de la masa se avisa como tracción entre dovelas
B1 = {"solo_c": 0.69, "solo_phi": 0.31, "c_phi": 0.50}


# ---------------------------------------------------------------------------------------------- utilidades
def ordenar_cabeza_pie(dovelas: Sequence[Dovela]) -> list[Dovela]:
    """Dovelas de la cabeza (más inclinada) al pie. `discretizar` las da por x creciente: según el lado del talud
    pueden venir de la cabeza al pie o al revés."""
    lista = list(dovelas)
    if lista[0].alfa < lista[-1].alfa:
        lista.reverse()
    return lista


def _barrido_raiz(g: Callable[[float], float | None], puntos: list[float], tol: float,
                  cercania: Callable[[float, float], float] | None = None) -> float | None:
    """Raíz de g en la grilla `puntos`: un cambio de signo entre dos valores consecutivos definidos, refinado por
    bisección. Sin `cercania` se toma el primero; con `cercania(x0, x1)` (clave de orden) el de menor clave."""
    valores = [g(x) for x in puntos]
    candidatos = []
    for (x0, g0), (x1, g1) in zip(zip(puntos, valores), zip(puntos[1:], valores[1:])):
        if g0 is None or g1 is None:
            continue
        if g0 == 0.0:
            candidatos.append((x0, x0, g0))
        elif (g0 > 0) != (g1 > 0):
            candidatos.append((x0, x1, g0))
        if cercania is None and candidatos:
            break
    if not candidatos:
        return None
    if cercania is not None:
        candidatos.sort(key=lambda c: cercania(c[0], c[1]))
    x0, x1, g0 = candidatos[0]
    if x0 == x1:
        return x0
    positivo_abajo = g0 > 0
    for _ in range(200):
        if x1 - x0 <= tol:
            break
        medio = (x0 + x1) / 2
        gm = g(medio)
        if gm is None:
            return None
        if gm == 0.0:
            return medio
        if (gm > 0) == positivo_abajo:
            x0 = medio
        else:
            x1 = medio
    return (x0 + x1) / 2


class _Problema:
    """Datos por dovela (ya ordenadas) y evaluación de Fm y Ff para un λ dado."""

    def __init__(self, dovelas: Sequence[Dovela], R: float, kh: float, kv: float, M_externo: float,
                 funcion: str) -> None:
        self.dovelas = ordenar_cabeza_pie(dovelas)
        d = self.dovelas
        self.n = len(d)
        self.R, self.kh, self.kv, self.M_externo = R, kh, kv, M_externo
        self.sin = [math.sin(math.radians(x.alfa)) for x in d]
        self.cos = [math.cos(math.radians(x.alfa)) for x in d]
        self.tan = [math.tan(math.radians(x.phi)) for x in d]
        self.Wp = [x.W * (1.0 - kv) + x.Q for x in d]
        self.dl = [x.largo_base for x in d]
        self.s0 = [x.c * dl - x.u * dl * tp for x, dl, tp in zip(d, self.dl, self.tan)]
        self.kW = [kh * x.W for x in d]
        self.sismo = [_sismo(x, kh, R) for x in d]
        # Función entre dovelas: 1 (Spencer) o semiseno (M-P) en la cara del pie de cada dovela; 0 en la última.
        x_cara, acumulado = [], 0.0
        for x in d:
            acumulado += x.b
            x_cara.append(acumulado)
        total = acumulado
        if funcion == "mp":
            self.f = [math.sin(math.pi * xc / total) for xc in x_cara]
        else:
            self.f = [1.0] * self.n
        self.f[-1] = 0.0
        self.den_momento = sum(w * s for w, s in zip(self.Wp, self.sin)) + sum(self.sismo) + M_externo / R
        # Límite inferior de F para que todos los m_α sean positivos.
        self.fs_lim = 0.0
        self.dovela_lim: int | None = None
        for i in range(self.n):
            if self.sin[i] < 0 and self.tan[i] > 0 and -self.sin[i] / self.cos[i] * self.tan[i] > self.fs_lim:
                self.fs_lim = -self.sin[i] / self.cos[i] * self.tan[i]
                self.dovela_lim = i + 1
        self.peso_total = sum(self.Wp)

    def fellenius_inicial(self) -> float:
        """FS de Fellenius (clásica) como arranque de F: el mismo cálculo de `fellenius`, sin construir filas."""
        if self.den_momento <= 0:
            return 1.0
        res = sum(self.dovelas[i].c * self.dl[i] + (self.Wp[i] * self.cos[i] - self.dovelas[i].u * self.dl[i])
                  * self.tan[i] for i in range(self.n))
        F = res / self.den_momento
        return F if F > 0 and math.isfinite(F) else 1.0

    # --- una pasada de la cabeza al pie con F y λ dados
    def marchar(self, F: float, lam: float):
        """Devuelve (N, E, X) por dovela, o None si algún m_α <= 0 o una ecuación es singular."""
        N, E, X = [], [], []
        e_prev = x_prev = 0.0
        for i in range(self.n):
            s, c, tp = self.sin[i], self.cos[i], self.tan[i]
            m = c + s * tp / F
            if m <= 0.0:
                return None
            a = self.Wp[i] + x_prev - self.s0[i] * s / F
            g = s - tp * c / F
            k = lam * self.f[i]
            den = 1.0 + g * k / m
            if abs(den) < 1e-9:
                return None
            e_i = (e_prev + self.kW[i] - self.s0[i] * c / F + g * a / m) / den
            x_i = k * e_i
            N.append((a - x_i) / m)
            E.append(e_i)
            X.append(x_i)
            e_prev, x_prev = e_i, x_i
        return N, E, X

    def resistencia(self, N: Sequence[float]) -> list[float]:
        return [self.s0[i] + N[i] * self.tan[i] for i in range(self.n)]

    def fm_de(self, N: Sequence[float]) -> float | None:
        if self.den_momento <= 0:
            return None
        return sum(self.resistencia(N)) / self.den_momento

    def ff_de(self, N: Sequence[float]) -> float | None:
        S = self.resistencia(N)
        den = sum(N[i] * self.sin[i] for i in range(self.n)) + sum(self.kW)
        if den <= 0:
            return None
        return sum(S[i] * self.cos[i] for i in range(self.n)) / den

    # --- FS (momentos o fuerzas) para un λ: punto fijo en F resuelto por secante, con barrido si falla
    def resolver(self, lam: float, por_momentos: bool, F0: float, tol: float = TOL_F):
        """(F, (N, E, X)) con F = Fm(λ) o Ff(λ) autoconsistente, o None."""
        formula = self.fm_de if por_momentos else self.ff_de

        def calc(F: float):
            est = self.marchar(F, lam)
            if est is None:
                return None
            nuevo = formula(est[0])
            if nuevo is None or not math.isfinite(nuevo):
                return None
            return nuevo, est

        suelo = self.fs_lim * 1.0000001
        x0 = max(F0, 1.05 * self.fs_lim, 1e-3)
        r0 = calc(x0)
        if r0 is not None:
            g0 = r0[0] - x0
            x1 = r0[0]
            for _ in range(60):
                if not (x1 > suelo) or not math.isfinite(x1):
                    break
                r1 = calc(x1)
                if r1 is None:
                    break
                g1 = r1[0] - x1
                if abs(g1) <= tol * max(1.0, abs(x1)):
                    return x1, r1[1]
                x2 = r1[0]                           # paso de punto fijo (estable)
                if g1 != g0:
                    sec = x1 - g1 * (x1 - x0) / (g1 - g0)
                    if math.isfinite(sec) and 0.5 * x1 <= sec <= 2.0 * x1:   # secante, sin saltos grandes
                        x2 = sec
                x0, g0, x1 = x1, g1, x2
        # Barrido: raíz de calc(F) - F en (fs_lim, FS_MAXIMO] más cercana al arranque (la solución continua)
        bajo = suelo if suelo > 0 else 1e-3
        razon = (FS_MAXIMO / bajo) ** (1 / (PUNTOS_BARRIDO - 1))
        puntos = [bajo * razon ** k for k in range(PUNTOS_BARRIDO)]

        def g(F: float) -> float | None:
            r = calc(F)
            return None if r is None else r[0] - F

        F = _barrido_raiz(g, puntos, tol, cercania=lambda a, b: abs(math.log((a + b) / 2 / max(F0, 1e-6))))
        if F is None:
            return None
        r = calc(F)
        return None if r is None else (F, r[1])

    # --- Fm y Ff con λ
    def evaluar(self, lam: float, F0: float):
        """(Fm, Ff, estado de Fm) o None si alguno no tiene solución."""
        fm = self.resolver(lam, True, F0)
        if fm is None:
            return None
        ff = self.resolver(lam, False, fm[0])
        if ff is None:
            return None
        return fm[0], ff[0], fm[1], ff[1]


# ---------------------------------------------------------------------------------------------- Spencer y M-P
def _filas(p: _Problema, F: float, N, E, X, por_momentos: bool = True) -> list[FilaDovela]:
    S = p.resistencia(N)
    filas = []
    for i in range(p.n):
        m = p.cos[i] + p.sin[i] * p.tan[i] / F
        if por_momentos:
            act, sis, res = p.Wp[i] * p.sin[i], p.sismo[i], S[i]
        else:
            act, sis, res = N[i] * p.sin[i], p.kW[i], S[i] * p.cos[i]
        filas.append(FilaDovela(numero=i + 1, actuante=act, sismo=sis, resistente=res, m_alfa=m,
                                normal=N[i], E=E[i], X=X[i]))
    return filas


def _avisos_comunes(p: _Problema, F: float, N, E, nombre: str) -> list[Aviso]:
    avisos: list[Aviso] = []
    for i in range(p.n):
        if N[i] - p.dovelas[i].u * p.dl[i] < 0 and p.dovelas[i].phi > 0:
            avisos.append(Aviso("normal_efectiva_negativa",
                                f"Dovela {i + 1}: la normal efectiva en la base es negativa "
                                f"({N[i] - p.dovelas[i].u * p.dl[i]:.2f} tonf); revise la presión de poros.", i + 1))
        m = p.cos[i] + p.sin[i] * p.tan[i] / F
        if 0 < m < 0.2:
            avisos.append(Aviso("m_alfa_bajo",
                                f"Dovela {i + 1}: m_α = {m:.3f} < 0.2. {nombre} es poco fiable con dovelas del pie "
                                "tan inclinadas; revise el círculo.", i + 1))
    minimo = min(E)
    if minimo < -TRACCION_APRECIABLE * p.peso_total:
        i = E.index(minimo) + 1
        avisos.append(Aviso("traccion_entre_dovelas",
                            f"{nombre}: aparece tracción entre dovelas ({minimo:.2f} tonf en la dovela {i}). El "
                            "resultado puede no ser realista; revise la geometría o los parámetros.", i))
    return avisos


def _sin_fs(nombre: str, p: _Problema, aviso: Aviso, extra: Sequence[Aviso] = ()) -> ResultadoFS:
    return ResultadoFS(nombre, None, 0.0, p.den_momento, 0, (), tuple(extra) + (aviso,))


USAR_NEWTON = True


def _resolver_lambda(p: _Problema, F0: float, tol_lambda: float) -> tuple[float | None, int]:
    """Solución robusta: λ con Fm(λ) = Ff(λ) por secante desde 0 y 0.3, con barrido y bisección si falla. Cada Fm y
    Ff se resuelve por separado (punto fijo en F). Devuelve (λ o None, evaluaciones de h)."""
    evaluaciones = 0
    cache: dict[float, float | None] = {}

    def h(lam: float):
        """Fm(λ) - Ff(λ), o None."""
        nonlocal evaluaciones
        if lam not in cache:
            evaluaciones += 1
            r = p.evaluar(lam, F0)           # siempre el mismo arranque: el resultado no depende del camino
            cache[lam] = None if r is None else r[0] - r[1]
        return cache[lam]

    lam = None
    l0, l1 = 0.0, 0.3
    h0 = h(l0)
    if h0 is not None and abs(h0) <= tol_lambda:
        lam = l0
    elif h0 is not None:
        h1 = h(l1)
        for _ in range(40):
            if h1 is None or not math.isfinite(h1):
                break
            if abs(h1) <= tol_lambda:
                lam = l1
                break
            if h1 == h0:
                break
            l2 = l1 - h1 * (l1 - l0) / (h1 - h0)
            if not math.isfinite(l2) or abs(l2) > 3 * LAMBDA_MAXIMO:
                break
            l0, h0, l1 = l1, h1, l2
            h1 = h(l1)
    if lam is not None and lam != 0.0:
        # La secante puede saltar a una raíz lejana y espuria (cerca de m_α = 0). Si entre 0 y esa raíz h cambia de
        # signo antes, la solución es la primera raíz que se encuentra al alejarse de λ = 0.
        previos = _barrido_raiz(h, [lam * k / 4 for k in range(4)] + [lam], tol_lambda / 10)
        if previos is not None:
            lam = previos
    if lam is None:
        puntos = [-LAMBDA_MAXIMO + 2 * LAMBDA_MAXIMO * k / (LAMBDA_PUNTOS - 1) for k in range(LAMBDA_PUNTOS)]
        lam = _barrido_raiz(h, puntos, tol_lambda / 10, cercania=lambda a, b: abs((a + b) / 2))
    return lam, evaluaciones


def _resolver_newton(p: _Problema, F0: float) -> tuple[float, float] | None:
    """(F, λ) con Fm = Ff = F resueltos juntos por Newton con jacobiano numérico, desde (F0, 0).

    Son las mismas ecuaciones que `_resolver_lambda` (la normal de cada dovela depende solo de F y λ), pero con
    unas 15 pasadas en lugar de unas 250. Si no converge limpiamente devuelve None y se usa el método robusto."""
    def residuos(F: float, lam: float):
        est = p.marchar(F, lam)
        if est is None:
            return None
        fm, ff = p.fm_de(est[0]), p.ff_de(est[0])
        if fm is None or ff is None:
            return None
        return fm - F, ff - F

    F, lam = max(F0, 1.05 * p.fs_lim, 1e-3), 0.0
    r = residuos(F, lam)
    if r is None:
        return None
    for _ in range(30):
        norma = max(abs(r[0]), abs(r[1]))
        if norma <= NEWTON_TOL * max(1.0, F):
            return F, lam
        hF, hL = 1e-6 * F, 1e-6
        rF, rL = residuos(F + hF, lam), residuos(F, lam + hL)
        if rF is None or rL is None:
            return None
        a, b = (rF[0] - r[0]) / hF, (rL[0] - r[0]) / hL
        c, d = (rF[1] - r[1]) / hF, (rL[1] - r[1]) / hL
        det = a * d - b * c
        if abs(det) < 1e-14:
            return None
        dF, dL = -(d * r[0] - b * r[1]) / det, -(-c * r[0] + a * r[1]) / det
        paso = min(1.0, 0.5 * F / abs(dF) if dF else 1.0, 0.5 / abs(dL) if dL else 1.0)
        for _ in range(10):
            Fn, Ln = F + paso * dF, lam + paso * dL
            if Fn > 1.0000001 * p.fs_lim and Fn > 1e-3 and abs(Ln) <= LAMBDA_MAXIMO:
                rn = residuos(Fn, Ln)
                if rn is not None and max(abs(rn[0]), abs(rn[1])) < norma:
                    F, lam, r = Fn, Ln, rn
                    break
            paso /= 2
        else:
            return None
    return None


def _gle(nombre: str, funcion: str, dovelas, R, kh, kv, M_externo, fs_inicial, tol_lambda) -> ResultadoFS:
    _validar(dovelas, R, kh, kv, M_externo)
    if fs_inicial is not None and not (math.isfinite(fs_inicial) and fs_inicial > 0):
        raise ValueError(f"fs_inicial debe ser un número mayor que 0 (se recibió {fs_inicial})")
    p = _Problema(dovelas, R, kh, kv, M_externo, funcion)
    if p.den_momento <= 0:
        return _sin_fs(nombre, p, Aviso("sin_momento_actuante",
                                        f"El momento actuante total es {p.den_momento:.2f} tonf (≤ 0): la masa no "
                                        "tiende a deslizar en este círculo y el FS no está definido."))
    F0 = fs_inicial if fs_inicial is not None else p.fellenius_inicial()
    evaluaciones = 0
    solucion = _resolver_newton(p, F0) if USAR_NEWTON else None
    est = None
    if solucion is not None:
        F, lam = solucion
        est = p.marchar(F, lam)
        # Newton puede caer en una raíz espuria cerca de m_α = 0 o de un polo de la marcha; esas soluciones traen
        # avisos (tracción, normal negativa, m_α bajo): en ese caso se usa el método robusto.
        if est is None or _avisos_comunes(p, F, est[0], est[1], nombre):
            est = None
        else:
            Fm, Ff = p.fm_de(est[0]), p.ff_de(est[0])
            evaluaciones = 1
    if est is None:
        lam, evaluaciones = _resolver_lambda(p, F0, tol_lambda)
        if lam is None:
            return _sin_fs(nombre, p, Aviso("sin_convergencia",
                                            f"{nombre}: no se encontró un λ que equilibre fuerzas y momentos; no se "
                                            "informa un FS para este círculo."))
        r = p.evaluar(lam, F0)
        if r is None:
            return _sin_fs(nombre, p, Aviso("sin_convergencia", f"{nombre}: el cálculo no convergió."))
        Fm, Ff, est = r[0], r[1], r[2]
    N, E, X = est
    if Fm is None or Ff is None or abs(Fm - Ff) > 1e-5 * max(1.0, Fm) or abs(E[-1]) > 1e-5 * max(1.0, p.peso_total):
        return _sin_fs(nombre, p, Aviso("sin_convergencia", f"{nombre}: el cálculo no convergió."))
    avisos = _avisos_comunes(p, Fm, N, E, nombre)
    filas = _filas(p, Fm, N, E, X)
    return ResultadoFS(nombre, Fm, sum(f.resistente for f in filas), p.den_momento, evaluaciones, tuple(filas),
                       tuple(avisos), lam=lam)


def spencer(dovelas: Sequence[Dovela], R: float, *, kh: float = 0.0, kv: float = 0.0, M_externo: float = 0.0,
            fs_inicial: float | None = None, tol: float = TOL_LAMBDA) -> ResultadoFS:
    """Spencer: la relación X/E entre dovelas es constante (función f = 1); λ hace Fm = Ff."""
    return _gle("Spencer", "spencer", dovelas, R, kh, kv, M_externo, fs_inicial, tol)


def morgenstern_price(dovelas: Sequence[Dovela], R: float, *, kh: float = 0.0, kv: float = 0.0,
                      M_externo: float = 0.0, fs_inicial: float | None = None,
                      tol: float = TOL_LAMBDA) -> ResultadoFS:
    """Morgenstern-Price con función semiseno: f(x) = sin[π(x - x_cabeza)/(x_pie - x_cabeza)]."""
    return _gle("Morgenstern-Price", "mp", dovelas, R, kh, kv, M_externo, fs_inicial, tol)


# ---------------------------------------------------------------------------------------------- Janbu
def factor_f0(dovelas: Sequence[Dovela]) -> tuple[float, float, float, float]:
    """(f0, b1, d/L, L) del factor de corrección de Janbu para la superficie de las dovelas.

    f0 = 1 + b1·[d/L - 1.4·(d/L)²]. L es la cuerda entre los extremos de la superficie y d la máxima distancia
    perpendicular de la superficie a la cuerda (con los vértices de las bases). b1 = 0.69 si todas las dovelas tienen
    φ' = 0, 0.31 si todas tienen c' = 0 y 0.50 en los demás casos (Rocscience, Slide2, métodos de análisis).
    """
    d = ordenar_cabeza_pie(dovelas)
    x = y = 0.0
    puntos = [(0.0, 0.0)]
    for dv in d:
        x += dv.b
        y -= dv.b * math.tan(math.radians(dv.alfa))
        puntos.append((x, y))
    (xa, ya), (xb, yb) = puntos[0], puntos[-1]
    L = math.hypot(xb - xa, yb - ya)
    dist = max(abs((xb - xa) * (ya - py) - (xa - px) * (yb - ya)) / L for px, py in puntos) if L > 0 else 0.0
    if all(dv.phi == 0 for dv in d):
        b1 = B1["solo_c"]
    elif all(dv.c == 0 for dv in d):
        b1 = B1["solo_phi"]
    else:
        b1 = B1["c_phi"]
    r = dist / L if L > 0 else 0.0
    return 1.0 + b1 * (r - 1.4 * r * r), b1, r, L


def janbu(dovelas: Sequence[Dovela], R: float, *, kh: float = 0.0, kv: float = 0.0, M_externo: float = 0.0,
          fs_inicial: float | None = None, tol: float = TOL_F, corregido: bool = True) -> ResultadoFS:
    """Janbu simplificado (X = 0, solo equilibrio de fuerzas) multiplicado por f0 (Janbu corregido).

    M_externo no interviene: el método no plantea equilibrio de momentos. `fs_sin_corregir` guarda F antes de f0.
    """
    _validar(dovelas, R, kh, kv, M_externo)
    nombre = "Janbu corregido" if corregido else "Janbu simplificado"
    p = _Problema(dovelas, R, kh, kv, M_externo, "spencer")
    F0 = fs_inicial if fs_inicial is not None else p.fellenius_inicial()
    r = p.resolver(0.0, False, F0, tol)
    if r is None:
        return _sin_fs(nombre, p, Aviso("sin_convergencia",
                                        f"{nombre}: no se encontró un FS por equilibrio de fuerzas para este "
                                        "círculo; no se informa."))
    F, (N, E, X) = r
    f0 = factor_f0(p.dovelas)[0] if corregido else 1.0
    avisos = [a for a in _avisos_comunes(p, F, N, E, nombre) if a.codigo != "traccion_entre_dovelas"]
    filas = _filas(p, F, N, E, X, por_momentos=False)
    den = sum(f.actuante + f.sismo for f in filas)
    return ResultadoFS(nombre, F * f0, sum(f.resistente for f in filas), den, 0, tuple(filas), tuple(avisos),
                       f0=f0 if corregido else None, fs_sin_corregir=F)
