import pytest
from taludes.motor.geometria import Polilinea, cortes_circulo, cruces

def test_interpolacion_y_rango():
    p = Polilinea(((0, 0), (10, 10), (20, 10)))
    assert p.y_en(5) == 5 and p.y_en(15) == 10
    with pytest.raises(ValueError):
        p.y_en(21)

@pytest.mark.parametrize("puntos", [((0, 0),), ((0, 0), (0, 1)), ((5, 0), (1, 1)), ((0, 0), (1, float("nan")))])
def test_polilinea_invalida(puntos):
    with pytest.raises(ValueError):
        Polilinea(puntos)

def test_cruces_entre_polilineas():
    a = Polilinea(((0, 0), (10, 10)))
    b = Polilinea(((0, 5), (10, 5)))
    assert cruces(a, b, 0, 10) == pytest.approx([5.0])

def test_cortes_circulo_con_talud():
    p = Polilinea(((0, 0), (10, 0), (20, 10), (40, 10)))
    pts = cortes_circulo(p, 12.0, 22.0, 20.0)
    assert pts == [pytest.approx((12.0, 2.0)), pytest.approx((28.0, 10.0))]

def test_cortes_en_un_valle_son_cuatro():
    p = Polilinea(((0, 10), (10, 10), (15, 3), (20, 10), (40, 10)))
    assert [round(x, 4) for x, _ in cortes_circulo(p, 15.0, 12.0, 7.0)] == [8.2918, 13.4468, 16.5532, 21.7082]
