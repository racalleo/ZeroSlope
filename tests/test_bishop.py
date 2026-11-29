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


def test_si_el_punto_fijo_no_converge_se_resuelve_por_biseccion():
    # Antes: max_iter=1 devolvía el primer iterado con "sin_convergencia". Ahora se recupera la raíz correcta.
    r = bishop(CASO_MAPLE["dovelas"], 1.0, max_iter=1)
    assert r.fs == pytest.approx(1.7755, rel=1e-3)
    assert not any(a.codigo == "sin_convergencia" for a in r.avisos)


# Caso de la revisión final: el punto fijo cae en un ciclo 0.961 <-> 3.001; la única raíz válida es 1.4162.
CICLO = [
    Dovela(b=2.352524779153557, alfa=-72.5797457024184, W=32.26042359077674, c=0, phi=10.267219427577142),
    Dovela(b=3.1310554688983103, alfa=-17.401168259614316, W=9.047507556037356, c=4.067292375271181,
           phi=31.004594739613854, u=25.785753550503582),
    Dovela(b=2.849811623865407, alfa=38.61040750542982, W=65.03015004153654, c=0, phi=39.89992620199535,
           u=16.171396473079195),
]

# Caso de la revisión final: la dovela del pie tiene resistencia negativa, pero hay raíces válidas en 1.3102 y 2.3355.
DOS_RAICES = [
    Dovela(b=1.5762931230732318, alfa=-59.11565445198437, W=27.6192370084898, c=4.217799715857057,
           phi=35.29821041535238, u=24.46809586993883),
    Dovela(b=1.7832028699267297, alfa=-10.690602916539547, W=61.24775434509237, c=0, phi=33.38304746497389,
           u=25.85924112608567),
    Dovela(b=0.7831454042203051, alfa=54.4464210678437, W=72.95563296188713, c=3.5299757248595736,
           phi=25.57955830785307),
]


@pytest.mark.parametrize("max_iter", [98, 99, 100, 101])
def test_ciclo_del_punto_fijo_da_la_raiz_correcta(max_iter):
    r = bishop(CICLO, 10.0, max_iter=max_iter)
    assert r.fs == pytest.approx(1.4162, rel=1e-3)
    assert r.suma_resistente / r.suma_actuante == pytest.approx(r.fs, rel=1e-3)
    assert not any(a.codigo == "sin_convergencia" for a in r.avisos)


@pytest.mark.parametrize("fs_inicial", [None, 0.5, 2.0, 10.0])
def test_dovela_del_pie_con_resistencia_negativa_no_se_declara_sin_solucion(fs_inicial):
    r = bishop(DOS_RAICES, 10.0, fs_inicial=fs_inicial)
    assert r.fs is not None
    assert min(abs(r.fs - 1.3102), abs(r.fs - 2.3355)) < 1e-3
    assert r.suma_resistente / r.suma_actuante == pytest.approx(r.fs, rel=1e-3)
    assert not any(a.codigo == "m_alfa_no_positivo" for a in r.avisos)


def test_bishop_avisa_normal_efectiva_negativa():
    # Dovela 1: W − u·b = 10 − 8·2 < 0 con φ' > 0 (mismos datos que en Fellenius)
    dovelas = [Dovela(b=2, alfa=30, W=10, c=1, phi=30, u=8), Dovela(b=2, alfa=10, W=100, c=1, phi=30)]
    r = bishop(dovelas, 10.0)
    assert ("normal_efectiva_negativa", 1) in [(a.codigo, a.dovela) for a in r.avisos]


@pytest.mark.parametrize("kwargs", [{"fs_inicial": float("nan")}, {"tol": float("nan")}, {"max_iter": 1.5},
                                    {"M_externo": float("nan")}, {"kh": float("nan")}])
def test_parametros_no_finitos_o_invalidos(kwargs):
    with pytest.raises(ValueError):
        bishop(CASO_MAPLE["dovelas"], 1.0, **kwargs)


def test_sin_momento_actuante():
    dovelas = [Dovela(b=2, alfa=-20, W=10, c=1, phi=30)]
    r = bishop(dovelas, 10.0)
    assert r.fs is None
    assert any(a.codigo == "sin_momento_actuante" for a in r.avisos)
