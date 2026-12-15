"""Janbu, Spencer y Morgenstern-Price: identidades exactas y casos de forma."""

import math

import pytest
from casos_geometria import ACADS_1A, ACADS_1C, ACADS_1D
from taludes.motor import Circulo, Material, Modelo, Polilinea, bishop, discretizar, fellenius
from taludes.motor.gle import _Problema, factor_f0, janbu, morgenstern_price, ordenar_cabeza_pie, spencer
from taludes.motor.metodos import ResultadoFS

C1C = Circulo(34.5, 42.57, 18.25)       # cerca del crítico de Bishop en ACADS 1(c)
C1A = Circulo(31.5, 48.6, 23.5)


def dovelas(caso, circulo, n=30):
    d = discretizar(caso["modelo"], circulo, n)
    assert d.valida
    return list(d.dovelas)


@pytest.fixture(scope="module")
def d1c():
    return dovelas(ACADS_1C, C1C)


def test_los_tres_devuelven_resultadofs(d1c):
    for f in (janbu, spencer, morgenstern_price):
        r = f(d1c, C1C.R)
        assert isinstance(r, ResultadoFS) and r.fs is not None and 0.5 < r.fs < 3
        assert len(r.filas) == len(d1c)


def test_fm_con_lambda_cero_es_bishop(d1c):
    p = _Problema(d1c, C1C.R, 0.0, 0.0, 0.0, "mp")
    fm = p.resolver(0.0, True, 1.0)[0]
    assert fm == pytest.approx(bishop(d1c, C1C.R, tol=1e-12).fs, abs=1e-6)


def test_ff_con_lambda_cero_es_janbu_sin_corregir(d1c):
    r = janbu(d1c, C1C.R)
    p = _Problema(d1c, C1C.R, 0.0, 0.0, 0.0, "spencer")
    assert r.fs_sin_corregir == pytest.approx(p.resolver(0.0, False, 1.0)[0], abs=1e-6)
    assert r.fs == pytest.approx(r.f0 * r.fs_sin_corregir, abs=1e-12)
    assert janbu(d1c, C1C.R, corregido=False).fs == pytest.approx(r.fs_sin_corregir, abs=1e-12)


def test_janbu_simplificado_con_formula_clasica(d1c):
    """F = Σ[(c'b + (W - ub)tan φ')/m_α·(1/cos α)] / Σ W tan α (kh = 0)."""
    r = janbu(d1c, C1C.R, corregido=False)
    F = r.fs
    num = den = 0.0
    for dv in d1c:
        a, ph = math.radians(dv.alfa), math.radians(dv.phi)
        b = dv.largo_base * math.cos(a)
        m = math.cos(a) + math.sin(a) * math.tan(ph) / F
        num += (dv.c * b + (dv.W - dv.u * b) * math.tan(ph)) / (m * math.cos(a))
        den += dv.W * math.tan(a)
    assert F == pytest.approx(num / den, abs=1e-6)


@pytest.mark.parametrize("caso,circulo,kh", [(ACADS_1A, C1A, 0.0), (ACADS_1C, C1C, 0.0), (ACADS_1D, C1C, 0.15)])
def test_equilibrio_final(caso, circulo, kh):
    d = dovelas(caso, circulo)
    for f in (spencer, morgenstern_price):
        r = f(d, circulo.R, kh=kh)
        assert r.fs is not None and r.lam is not None
        assert abs(r.filas[-1].E) < 1e-6 and r.filas[-1].X == 0.0
        # Fm = Ff en la solución, calculados de forma independiente
        p = _Problema(d, circulo.R, kh, 0.0, 0.0, "mp" if f is morgenstern_price else "spencer")
        ev = p.evaluar(r.lam, r.fs)
        assert ev[0] == pytest.approx(ev[1], abs=1e-6) and ev[0] == pytest.approx(r.fs, abs=1e-6)
        # equilibrio vertical global: Σ (W' - N cos α - S sin α/F) = X_0 - X_n = 0
        S = [r.fs and (dv.c * dv.largo_base + (fl.normal - dv.u * dv.largo_base) * math.tan(math.radians(dv.phi)))
             for dv, fl in zip(p.dovelas, r.filas)]
        vert = sum(p.Wp[i] - r.filas[i].normal * p.cos[i] - S[i] / r.fs * p.sin[i] for i in range(p.n))
        assert vert == pytest.approx(0.0, abs=1e-6)


def test_con_phi_cero_todos_coinciden():
    modelo = Modelo(ACADS_1A["modelo"].superficie, (Material("arcilla", 20.0, 20.0, 30.0, 0.0),), y_fondo=20.0,
                    gamma_w=9.81)
    d = list(discretizar(modelo, C1A, 30).dovelas)
    fe = fellenius(d, C1A.R).fs
    assert bishop(d, C1A.R, tol=1e-12).fs == pytest.approx(fe, abs=1e-6)
    assert spencer(d, C1A.R).fs == pytest.approx(fe, abs=1e-6)
    assert morgenstern_price(d, C1A.R).fs == pytest.approx(fe, abs=1e-6)


def _espejo(modelo: Modelo, ancho: float) -> Modelo:
    def esp(p: Polilinea) -> Polilinea:
        return Polilinea(tuple((ancho - x, y) for x, y in reversed(p.puntos)))
    return Modelo(esp(modelo.superficie), modelo.materiales, y_fondo=modelo.y_fondo,
                  contactos=tuple(esp(c) for c in modelo.contactos), gamma_w=modelo.gamma_w)


@pytest.mark.parametrize("kh", [0.0, 0.15])
def test_talud_espejado_da_el_mismo_fs(kh):
    modelo = ACADS_1C["modelo"]
    espejo = _espejo(modelo, 90.0)
    c2 = Circulo(90.0 - C1C.xc, C1C.yc, C1C.R)
    a = list(discretizar(modelo, C1C, 30).dovelas)
    b = list(discretizar(espejo, c2, 30).dovelas)
    for f in (janbu, spencer, morgenstern_price, bishop, fellenius):
        assert f(a, C1C.R, kh=kh).fs == pytest.approx(f(b, C1C.R, kh=kh).fs, abs=1e-6), f.__name__


def test_orden_cabeza_pie(d1c):
    o = ordenar_cabeza_pie(d1c)
    assert o[0].alfa >= o[-1].alfa
    assert ordenar_cabeza_pie(list(reversed(d1c))) == o


def test_factor_f0_y_b1():
    f0, b1, r, L = factor_f0(dovelas(ACADS_1C, C1C))
    assert b1 == 0.50 and L > 0 and 0 < r < 0.5
    assert f0 == pytest.approx(1 + 0.5 * (r - 1.4 * r * r))
    arcilla = Modelo(ACADS_1A["modelo"].superficie, (Material("a", 20, 20, 30.0, 0.0),), y_fondo=20.0, gamma_w=9.81)
    assert factor_f0(list(discretizar(arcilla, C1A, 30).dovelas))[1] == 0.69
    arena = Modelo(ACADS_1A["modelo"].superficie, (Material("a", 20, 20, 0.0, 30.0),), y_fondo=20.0, gamma_w=9.81)
    assert factor_f0(list(discretizar(arena, C1A, 30).dovelas))[1] == 0.31


def test_el_factor_f0_usa_la_flecha_geometrica():
    """Superficie circular simétrica: d/L = (1 - cos(θ/2)) / (2 sin(θ/2)) con θ el ángulo central."""
    modelo = ACADS_1A["modelo"]
    c = Circulo(40.0, 45.0, 22.0)
    disc = discretizar(modelo, c, 200)
    f0, b1, r, L = factor_f0(disc.dovelas)
    theta = 2 * math.asin((L / 2) / c.R)
    esperado = (1 - math.cos(theta / 2)) / (2 * math.sin(theta / 2))
    assert r == pytest.approx(esperado, rel=2e-3)


def test_sin_momento_actuante_no_da_fs():
    d = list(discretizar(ACADS_1A["modelo"], C1A, 20).dovelas)
    d = [type(x)(b=x.b, alfa=-abs(x.alfa) - 5, W=x.W, c=x.c, phi=x.phi) for x in d]
    r = spencer(d, 20.0)
    assert r.fs is None and r.avisos


def test_sin_convergencia_nunca_da_numero():
    """mα <= 0 en el pie con F pequeño y sin raíz válida: fs None con aviso, nunca un número."""
    d = list(discretizar(ACADS_1A["modelo"], C1A, 20).dovelas)
    malas = [type(x)(b=x.b, alfa=x.alfa, W=x.W, c=0.0, phi=89.0, u=x.W / x.b * 5) for x in d]
    for f in (spencer, morgenstern_price, janbu):
        r = f(malas, C1A.R)
        assert r.fs is None or (math.isfinite(r.fs) and r.fs > 0)
        if r.fs is None:
            assert r.avisos


def test_valida_argumentos(d1c):
    for f in (janbu, spencer, morgenstern_price):
        with pytest.raises(ValueError):
            f([], 10.0)
        with pytest.raises(ValueError):
            f(d1c, 0.0)
        with pytest.raises(ValueError):
            f(d1c, 10.0, kh=1.2)


def test_spencer_no_toma_la_raiz_espuria_lejana():
    """ACADS 1(d): la secante en λ salta a una raíz con F = 0.94 y m_α casi nulo; la correcta está entre 0 y esa."""
    c = Circulo(35.9978463747308, 50.0, 25.68035714285714)
    d = dovelas(ACADS_1D, c)
    r = spencer(d, c.R, kh=0.15)
    assert 0.99 < r.fs < 1.03 and 0.4 < r.lam < 0.6
    assert not r.avisos
    assert abs(morgenstern_price(d, c.R, kh=0.15).fs - r.fs) < 0.03


@pytest.mark.parametrize("caso,circulo,kh", [(ACADS_1A, C1A, 0.0), (ACADS_1C, C1C, 0.0), (ACADS_1D, C1C, 0.15),
                                             (ACADS_1D, Circulo(35.9978463747308, 50.0, 25.68035714285714), 0.15)])
def test_newton_y_metodo_robusto_dan_lo_mismo(caso, circulo, kh, monkeypatch):
    """La optimización (Newton conjunto en F y λ) no cambia el resultado respecto del método robusto."""
    from taludes.motor import gle
    d = dovelas(caso, circulo)
    for f in (spencer, morgenstern_price):
        monkeypatch.setattr(gle, "USAR_NEWTON", True)
        a = f(d, circulo.R, kh=kh)
        monkeypatch.setattr(gle, "USAR_NEWTON", False)
        b = f(d, circulo.R, kh=kh)
        assert a.fs == pytest.approx(b.fs, abs=1e-6) and a.lam == pytest.approx(b.lam, abs=1e-5)


def test_un_resultado_con_avisos_de_newton_se_resuelve_con_el_metodo_robusto():
    """Circulo (39.97; 37) con tangente 24.07 en ACADS 1(d): Newton cae en una raíz con tracción; sale la limpia."""
    c = Circulo(39.9748743718593, 37.0, 37.0 - 24.071428571428573)
    r = spencer(dovelas(ACADS_1D, c), c.R, kh=0.15)
    assert r.fs == pytest.approx(1.265, abs=2e-3) and not r.avisos
