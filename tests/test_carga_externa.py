import pytest
from taludes.motor import Dovela, bishop, fellenius

BASE = [Dovela(b=2, alfa=-10, W=20, c=2, phi=25, u=1, d=8), Dovela(b=2, alfa=25, W=40, c=2, phi=25, u=1, d=7)]

def con(Q, W_extra=0.0):
    return [Dovela(b=d.b, alfa=d.alfa, W=d.W + (W_extra if i == 1 else 0), c=d.c, phi=d.phi, u=d.u, d=d.d,
                   Q=(Q if i == 1 else 0.0)) for i, d in enumerate(BASE)]

@pytest.mark.parametrize("metodo", [fellenius, bishop])
def test_sin_sismo_Q_equivale_a_mas_peso(metodo):
    assert metodo(con(Q=15), 10.0).fs == pytest.approx(metodo(con(Q=0, W_extra=15), 10.0).fs, rel=1e-9)

@pytest.mark.parametrize("metodo", [fellenius, bishop])
def test_con_sismo_Q_no_recibe_fuerza_sismica(metodo):
    r_q = metodo(con(Q=15), 10.0, kh=0.2)
    r_w = metodo(con(Q=0, W_extra=15), 10.0, kh=0.2)
    assert r_q.fs > r_w.fs                                    # menos momento sísmico
    assert sum(f.sismo for f in r_q.filas) == pytest.approx(0.2 * (20 * 8 + 40 * 7) / 10.0)

@pytest.mark.parametrize("valor", [-1.0, float("nan"), float("inf")])
def test_Q_invalida(valor):
    with pytest.raises(ValueError, match="Q"):
        Dovela(b=1, alfa=0, W=1, c=0, phi=0, Q=valor)
