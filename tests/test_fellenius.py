import pytest

from casos import CASO_MAPLE, PUCE_A, PUCE_B, PUCE_C
from taludes.motor import Dovela, fellenius


def test_maple_fellenius_clasica():
    r = fellenius(CASO_MAPLE["dovelas"], CASO_MAPLE["R"])
    assert r.fs == pytest.approx(1.6758, rel=0.005)
    assert r.metodo == "Fellenius (clásica)"


def test_maple_fellenius_hvorslev():
    r = fellenius(CASO_MAPLE["dovelas"], CASO_MAPLE["R"], variante="hvorslev")
    assert r.fs == pytest.approx(1.7463, rel=0.005)
    assert r.metodo == "Fellenius (Hvorslev)"


@pytest.mark.parametrize("caso, esperado", [(PUCE_A, 2.03), (PUCE_B, 1.99), (PUCE_C, 2.90)])
def test_puce_estatico_hvorslev(caso, esperado):
    r = fellenius(caso["dovelas"], caso["R"], variante="hvorslev", M_externo=caso["M_externo"])
    assert r.fs == pytest.approx(esperado, rel=0.005)


@pytest.mark.parametrize("caso, esperado", [(PUCE_A, 0.91), (PUCE_B, 0.93), (PUCE_C, 1.16)])
def test_puce_pseudoestatico_hvorslev(caso, esperado):
    r = fellenius(caso["dovelas"], caso["R"], variante="hvorslev", kh=0.336, M_externo=caso["M_externo"])
    assert r.fs == pytest.approx(esperado, rel=0.005)


def test_puce_c_clasica_es_mas_conservadora():
    r = fellenius(PUCE_C["dovelas"], PUCE_C["R"], M_externo=PUCE_C["M_externo"])
    assert r.fs == pytest.approx(2.842, rel=0.005)


def test_kv_equivale_a_reducir_el_peso():
    base = PUCE_C["dovelas"]
    r1 = fellenius(base, 55.0, kh=0.2, kv=0.1)
    reducidas = [Dovela(b=d.b, alfa=d.alfa, W=d.W * 0.9, c=d.c, phi=d.phi, u=d.u, d=d.d, dl=d.dl) for d in base]
    r2 = fellenius(reducidas, 55.0, kh=0.2 / 0.9)
    assert r1.fs == pytest.approx(r2.fs, rel=1e-9)


def test_filas_y_sumas_cuadran():
    r = fellenius(PUCE_A["dovelas"], PUCE_A["R"], variante="hvorslev")
    assert len(r.filas) == 11
    assert r.suma_actuante == pytest.approx(284.31, abs=0.05)   # Σ M_act del informe
    assert r.suma_resistente == pytest.approx(576.47, abs=0.2)  # Σ M_res del informe
    assert r.fs == pytest.approx(r.suma_resistente / r.suma_actuante)


def test_sin_momento_actuante_no_divide_por_cero():
    dovelas = [Dovela(b=2, alfa=-20, W=10, c=1, phi=30), Dovela(b=2, alfa=0, W=10, c=1, phi=30)]
    r = fellenius(dovelas, 10.0)
    assert r.fs is None
    assert [a.codigo for a in r.avisos] == ["sin_momento_actuante"]


def test_normal_efectiva_negativa_avisa_sin_recortar():
    # Dovela 1: N' = 10·cos30 − 6·2/cos30 = −5.20 < 0
    dovelas = [Dovela(b=2, alfa=30, W=10, c=1, phi=30, u=6), Dovela(b=2, alfa=10, W=100, c=1, phi=30)]
    r = fellenius(dovelas, 10.0)
    assert r.fs == pytest.approx(2.6022, rel=1e-3)
    assert [(a.codigo, a.dovela) for a in r.avisos] == [("normal_efectiva_negativa", 1)]


@pytest.mark.parametrize("kwargs", [{"variante": "otra"}, {"kh": -0.1}, {"kv": 1.0}, {"kh": float("nan")},
                                    {"kv": float("nan")}, {"M_externo": float("nan")},
                                    {"M_externo": float("inf")}])
def test_parametros_invalidos(kwargs):
    with pytest.raises(ValueError):
        fellenius(PUCE_A["dovelas"], 42.5, **kwargs)


def test_lista_vacia_o_radio_invalido():
    with pytest.raises(ValueError):
        fellenius([], 10.0)
    with pytest.raises(ValueError):
        fellenius(PUCE_A["dovelas"], 0.0)
    with pytest.raises(ValueError):
        fellenius(PUCE_A["dovelas"], float("nan"))
