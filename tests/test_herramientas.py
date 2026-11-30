import pytest

from taludes.gui import herramientas as h
from taludes.gui.vista import Vista
from taludes.proyecto import proyecto_ejemplo


@pytest.fixture
def vista():
    v = Vista(800, 600)
    v.escala, v.x0, v.y0 = 10.0, -5.0, -10.0     # (x, y) -> ((x + 5) * 10, 600 - (y + 10) * 10)
    return v


def test_punto_mas_cercano_superficie(vista):
    p = proyecto_ejemplo()
    px, py = vista.a_pantalla(12.0, 10.0)
    assert h.punto_mas_cercano(p, vista, px + 3, py - 2, 8) == (("superficie",), 1)


def test_punto_mas_cercano_contacto_y_freatico(vista):
    p = proyecto_ejemplo()
    px, py = vista.a_pantalla(45.0, -2.0)
    assert h.punto_mas_cercano(p, vista, px, py, 8) == (("contacto", 0), 1)
    px, py = vista.a_pantalla(0.0, 4.0)
    assert h.punto_mas_cercano(p, vista, px, py, 8) == (("freatico",), 0)


def test_punto_mas_cercano_fuera_de_tolerancia(vista):
    p = proyecto_ejemplo()
    px, py = vista.a_pantalla(12.0, 10.0)
    assert h.punto_mas_cercano(p, vista, px + 20, py, 8) is None


def test_punto_mas_cercano_empate_gana_la_superficie(vista):
    p = proyecto_ejemplo()
    p.contactos[0][0] = [0.0, 10.0]                # coincide con el extremo de la superficie
    px, py = vista.a_pantalla(0.0, 10.0)
    assert h.punto_mas_cercano(p, vista, px, py, 8) == (("superficie",), 0)


def test_segmento_mas_cercano(vista):
    p = proyecto_ejemplo()
    px, py = vista.a_pantalla(19.5, 5.0)             # sobre el talud, segmento 1 (12,10)-(27,0): y = 10 - (x-12)*2/3
    r = h.segmento_mas_cercano(p, vista, px + 2, py, 6)
    assert r[0] == ("superficie",) and r[1] == 1
    x, y = r[2]
    assert y == pytest.approx(10 - (x - 12) * 2 / 3)
    assert x == pytest.approx(19.5, abs=0.5)


def test_segmento_mas_cercano_nada(vista):
    p = proyecto_ejemplo()
    px, py = vista.a_pantalla(20.0, 20.0)
    assert h.segmento_mas_cercano(p, vista, px, py, 6) is None


def test_segmento_solo_ref(vista):
    p = proyecto_ejemplo()
    px, py = vista.a_pantalla(19.5, 5.0)
    assert h.segmento_mas_cercano(p, vista, px, py, 6, solo_ref=("freatico",)) is None


def test_carga_puntual_y_distribuida(vista):
    p = proyecto_ejemplo()
    p.agregar_carga_puntual(5.0, 10.0)
    p.agregar_carga_distribuida(30.0, 40.0, 5.0)
    px, py = vista.a_pantalla(5.0, 10.0)
    assert h.carga_mas_cercana(p, vista, px + 2, py - 20) == ("puntual", 0)
    assert h.carga_mas_cercana(p, vista, px + 40, py - 20) is None
    px, py = vista.a_pantalla(35.0, 0.0)
    assert h.carga_mas_cercana(p, vista, px, py - 10) == ("distribuida", 0)
    assert h.carga_mas_cercana(p, vista, px, py - 80) is None


def test_franjas_ejemplo():
    p = proyecto_ejemplo()
    fr = h.franjas(p)
    assert [e for e, _ in fr] == [0, 1]
    arriba = dict(fr)[0]
    # el estrato 1 sube hasta la superficie en el extremo izquierdo y queda por debajo del contacto
    assert (0.0, 10.0) in arriba and (0.0, 6.0) in arriba
    abajo = dict(fr)[1]
    assert (45.0, -10.0) in abajo and (45.0, -2.0) in abajo


def test_franjas_recorta_contacto_a_la_superficie():
    p = proyecto_ejemplo()
    # el contacto (0,6)-(45,-2) corta la superficie en el talud: debe haber un vértice en el cruce
    xs = {x for x, _ in dict(h.franjas(p))[0]}
    cruce = next(x for x in xs if 12 < x < 27)
    assert 6 - 8 * cruce / 45 == pytest.approx(10 - (cruce - 12) * 2 / 3, abs=1e-6)


def test_franjas_modelo_invalido_no_lanza():
    p = proyecto_ejemplo()
    p.superficie = [[5, 1], [2, 1]]
    assert h.franjas(p) == []
    p = proyecto_ejemplo()
    p.contactos[0] = [[3.0, 2.0], [3.0, 1.0]]
    h.franjas(p)       # no lanza


def test_trazado():
    t = h.Trazado()
    t.agregar(0, 5)
    t.agregar(3, 6)
    assert t.listo()
    with pytest.raises(ValueError, match="derecha"):
        t.agregar(3, 7)
    with pytest.raises(ValueError):
        t.agregar(2, 7)
    assert len(t.puntos) == 2
    t.quitar_ultimo()
    assert not t.listo()
    t.limpiar()
    assert t.puntos == []


def test_contacto_recortado_nunca_sobre_la_superficie():
    p = proyecto_ejemplo()
    pts = h.contacto_recortado(p, 0)
    assert pts[0] == (0.0, 6.0) and pts[-1] == (45.0, -2.0)
    for x, y in pts:
        sup = 10.0 if x <= 12 else max(10 - (x - 12) * 2 / 3, 0.0)
        assert y <= sup + 1e-9
    assert h.contacto_recortado(p, 5) == []
