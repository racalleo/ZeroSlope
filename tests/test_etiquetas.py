"""Fase 9, T4: colocación de etiquetas sin superponer (lógica pura, sin Qt)."""

from taludes.gui import etiquetas as e


def test_choca_y_no_choca():
    assert e.choca((0, 0, 10, 10), (5, 5, 15, 15))
    assert not e.choca((0, 0, 10, 10), (10, 0, 20, 10))          # solo se tocan en el borde
    assert not e.choca((0, 0, 10, 10), (30, 30, 40, 40))
    assert e.choca((0, 0, 10, 10), (11, 0, 20, 10), holgura=2.0)  # con holgura, 1 px de separación ya choca


def test_sin_colision_toma_la_posicion_ideal():
    c = e.Colocador((0, 0, 400, 300))
    r = c.colocar(e.candidatos(200, 150, 80, 14))
    assert r == e.rect_centrado(200, 150, 80, 14)


def test_con_colision_se_desplaza_y_no_se_solapa():
    c = e.Colocador((0, 0, 400, 300))
    c.ocupar(e.rect_centrado(200, 150, 80, 14))                    # algo ya ocupa el lugar ideal
    r = c.colocar(e.candidatos(200, 150, 80, 14))
    assert r is not None and r != e.rect_centrado(200, 150, 80, 14)
    assert not e.choca(r, e.rect_centrado(200, 150, 80, 14))


def test_dos_etiquetas_iguales_no_se_solapan():
    c = e.Colocador((0, 0, 400, 300))
    a = c.colocar(e.candidatos(200, 150, 80, 14))
    b = c.colocar(e.candidatos(200, 150, 80, 14))
    d = c.colocar(e.candidatos(200, 150, 80, 14))
    assert a and b and d
    assert not e.choca(a, b) and not e.choca(a, d) and not e.choca(b, d)


def test_sin_posicion_posible_se_omite():
    c = e.Colocador((0, 0, 100, 30))
    c.ocupar((0, 0, 100, 30))                                      # toda la vista ocupada
    assert c.colocar(e.candidatos(50, 15, 40, 12)) is None


def test_nunca_se_sale_de_los_limites():
    c = e.Colocador((0, 0, 100, 100))
    assert c.colocar([e.rect_centrado(2, 50, 40, 12)]) is None     # asomaría por la izquierda
    assert c.colocar([e.rect_centrado(2, 50, 40, 12), e.rect_centrado(50, 50, 40, 12)]) == (30, 44, 70, 56)


def test_no_se_dibuja_sobre_una_zona_reservada():
    leyenda = (10, 200, 120, 280)
    c = e.Colocador((0, 0, 400, 300))
    c.ocupar(leyenda)
    for cx, cy in ((60, 240), (30, 215), (100, 270)):
        r = c.colocar(e.candidatos(cx, cy, 70, 14))
        assert r is None or not e.choca(r, leyenda)
