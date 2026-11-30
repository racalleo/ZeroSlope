import pytest

from taludes.gui.vista import ESCALA_MAX, ESCALA_MIN, Vista, ajustar_a_grilla


def vista():
    v = Vista(800, 600)
    v.escala, v.x0, v.y0 = 10.0, -5.0, -10.0
    return v


def test_ida_y_vuelta():
    v = vista()
    for x, y in ((0.0, 0.0), (12.5, 3.25), (-4.0, 40.0)):
        px, py = v.a_pantalla(x, y)
        assert v.a_mundo(px, py) == pytest.approx((x, y))


def test_eje_y_invertido():
    v = vista()
    # la esquina inferior izquierda del mundo (x0, y0) esta abajo a la izquierda de la pantalla
    assert v.a_pantalla(-5.0, -10.0) == pytest.approx((0.0, 600.0))
    assert v.a_pantalla(-5.0, 0.0)[1] < v.a_pantalla(-5.0, -10.0)[1]


def test_zoom_mantiene_el_punto_bajo_el_cursor():
    v = vista()
    px, py = 300.0, 200.0
    antes = v.a_mundo(px, py)
    v.zoom(px, py, 1.7)
    assert v.escala == pytest.approx(17.0)
    assert v.a_mundo(px, py) == pytest.approx(antes)
    v.zoom(px, py, 0.4)
    assert v.a_mundo(px, py) == pytest.approx(antes)


def test_limites_de_escala():
    v = vista()
    v.zoom(0, 0, 1e9)
    assert v.escala == ESCALA_MAX == 2000
    v.zoom(0, 0, 1e-9)
    assert v.escala == ESCALA_MIN == 0.5


def test_desplazar():
    v = vista()
    antes = v.a_mundo(100.0, 100.0)
    v.desplazar(30.0, -20.0)
    assert v.a_mundo(130.0, 80.0) == pytest.approx(antes)


def test_ajustar_deja_todo_visible_y_centrado():
    v = Vista(800, 600)
    v.ajustar(0.0, -10.0, 45.0, 10.0, margen=40)
    for x, y in ((0.0, -10.0), (45.0, 10.0), (0.0, 10.0), (45.0, -10.0)):
        px, py = v.a_pantalla(x, y)
        assert 40 - 1e-6 <= px <= 760 + 1e-6 and 40 - 1e-6 <= py <= 560 + 1e-6
    # centrado
    cx, cy = v.a_pantalla(22.5, 0.0)
    assert (cx, cy) == pytest.approx((400.0, 300.0))
    # limitado por el ancho: 720 px para 45 m = 16 px/m
    assert v.escala == pytest.approx(16.0)


def test_ajustar_recuadro_degenerado():
    v = Vista(800, 600)
    v.ajustar(5.0, 5.0, 5.0, 5.0)
    assert ESCALA_MIN <= v.escala <= ESCALA_MAX
    assert v.a_pantalla(5.0, 5.0) == pytest.approx((400.0, 300.0))


def test_redimensionar_conserva_la_escala():
    v = vista()
    v.redimensionar(1000, 700)
    assert (v.ancho, v.alto) == (1000, 700) and v.escala == 10.0


def test_ajustar_a_grilla():
    assert ajustar_a_grilla(1.26, 0.5) == pytest.approx(1.5)
    assert ajustar_a_grilla(-0.2, 0.5) == pytest.approx(-0.0)
    assert ajustar_a_grilla(3.3, 0.0) == 3.3        # sin paso: no cambia
