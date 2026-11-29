import math

import pytest

from taludes.motor import Dovela


def test_largo_base_se_calcula_con_b_y_alfa():
    d = Dovela(b=6.39, alfa=-42.62, W=29.93, c=6.5, phi=0.0)
    assert d.largo_base == pytest.approx(6.39 / math.cos(math.radians(42.62)))


def test_largo_base_dado_se_respeta():
    d = Dovela(b=6.39, alfa=-42.62, W=29.93, c=6.5, phi=0.0, dl=8.68)
    assert d.largo_base == 8.68


@pytest.mark.parametrize("campo, valor", [
    ("b", 0.0), ("b", -1.0), ("alfa", 90.0), ("alfa", -90.0), ("W", -0.1),
    ("c", -0.1), ("phi", -1.0), ("phi", 90.0), ("u", -0.1), ("dl", 0.0),
])
def test_datos_imposibles_dan_error_en_espanol(campo, valor):
    datos = dict(b=5.0, alfa=10.0, W=50.0, c=2.0, phi=30.0)
    datos[campo] = valor
    with pytest.raises(ValueError, match=campo):
        Dovela(**datos)


@pytest.mark.parametrize("campo", ["b", "alfa", "W", "c", "phi", "u", "d", "dl"])
@pytest.mark.parametrize("valor", [float("nan"), float("inf")])
def test_valores_no_finitos_dan_error(campo, valor):
    datos = dict(b=5.0, alfa=10.0, W=50.0, c=2.0, phi=30.0)
    datos[campo] = valor
    with pytest.raises(ValueError, match=campo):
        Dovela(**datos)
