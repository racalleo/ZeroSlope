import pytest

from casos import CASO_MAPLE, PUCE_A, PUCE_B, PUCE_C
from taludes.motor import Dovela, bishop, fellenius


def test_maple_bishop():
    r = bishop(CASO_MAPLE["dovelas"], CASO_MAPLE["R"])
    assert r.fs == pytest.approx(1.7755, rel=0.005)
    assert r.metodo == "Bishop simplificado"
    assert 1 <= r.iteraciones <= 100
    assert all(f.m_alfa is not None for f in r.filas)


@pytest.mark.parametrize("caso, estatico, pseudo", [
    (PUCE_A, 2.03, 0.91), (PUCE_B, 1.99, 0.93), (PUCE_C, 2.93, 1.17)])
def test_puce_bishop(caso, estatico, pseudo):
    r = bishop(caso["dovelas"], caso["R"], M_externo=caso["M_externo"])
    assert r.fs == pytest.approx(estatico, rel=0.005)
    r = bishop(caso["dovelas"], caso["R"], kh=0.336, M_externo=caso["M_externo"])
    assert r.fs == pytest.approx(pseudo, rel=0.005)


def test_con_phi_cero_bishop_igual_a_fellenius():
    a = bishop(PUCE_A["dovelas"], 42.5).fs
    b = fellenius(PUCE_A["dovelas"], 42.5).fs
    assert a == pytest.approx(b, rel=1e-9)


def test_fs_inicial_no_cambia_el_resultado():
    a = bishop(CASO_MAPLE["dovelas"], 1.0).fs
    b = bishop(CASO_MAPLE["dovelas"], 1.0, fs_inicial=3.0).fs
    assert a == pytest.approx(b, abs=2e-4)


def test_pie_empinado_converge_y_avisa_m_alfa_bajo():
    # Fellenius da 1.405, y ahí m_α de la dovela 1 es negativo (límite m_α > 0: FS > tan62·tan38 = 1.469).
    # La solución válida es FS = 2.4475 con m_α,1 = 0.188.
    dovelas = [Dovela(b=1, alfa=-62, W=8, c=0.5, phi=38), Dovela(b=4, alfa=40, W=80, c=2, phi=38)]
    r = bishop(dovelas, 10.0)
    assert r.fs == pytest.approx(2.4475, rel=1e-3)
    assert r.filas[0].m_alfa == pytest.approx(0.188, abs=2e-3)
    assert [(a.codigo, a.dovela) for a in r.avisos] == [("m_alfa_bajo", 1)]


def test_sin_solucion_con_m_alfa_positivo():
    # La dovela 1 tiene resistencia negativa (c = 0, u·b > W): cerca del límite su término tiende a −∞.
    dovelas = [Dovela(b=1, alfa=-62, W=8, c=0, phi=38, u=20), Dovela(b=4, alfa=40, W=80, c=2, phi=38)]
    r = bishop(dovelas, 10.0)
    assert r.fs is None
    assert any(a.codigo == "m_alfa_no_positivo" and a.dovela == 1 for a in r.avisos)


def test_sin_convergencia_avisa():
    r = bishop(CASO_MAPLE["dovelas"], 1.0, max_iter=1, tol=1e-12)
    assert any(a.codigo == "sin_convergencia" for a in r.avisos)
    assert r.fs is not None


def test_sin_momento_actuante():
    dovelas = [Dovela(b=2, alfa=-20, W=10, c=1, phi=30)]
    r = bishop(dovelas, 10.0)
    assert r.fs is None
    assert any(a.codigo == "sin_momento_actuante" for a in r.avisos)
