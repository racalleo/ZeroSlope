"""Fase 9, T4: círculo crítico solo con el arco de falla, encuadre sin el centro y etiquetas sin superponer."""

from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6")

from casos_memoria import proyecto_de, resultado_de  # noqa: E402
from taludes.documento import Documento  # noqa: E402
from taludes.gui.app import crear_aplicacion  # noqa: E402
from taludes.gui.etiquetas import choca  # noqa: E402
from taludes.gui.lienzo_resultados import LienzoCirculoCritico  # noqa: E402
from taludes.gui.lienzo_talud import LienzoModelo  # noqa: E402
from taludes.motor.modelo import Circulo  # noqa: E402
from taludes.proyecto import proyecto_ejemplo  # noqa: E402


@pytest.fixture(scope="session")
def qapp():
    return crear_aplicacion()


def _lienzo(analisis, proyecto=None):
    doc = Documento(proyecto or proyecto_de())
    lienzo = LienzoCirculoCritico(doc)
    lienzo.resize(1100, 600)
    lienzo.show()
    lienzo.mostrar(analisis, "Bishop simplificado - Estática\nFS = 1.5", "cumple")
    lienzo.ajustar_vista()
    return lienzo


def test_se_dibuja_solo_el_arco_de_entrada_a_salida(qapp):
    crit = resultado_de().estatico.critico_bishop
    lienzo = _lienzo(crit)
    arcos = [it for it in lienzo._items if "arco" in it["tags"]]
    assert len(arcos) == 1
    c = arcos[0]["c"]
    d = crit.discretizacion
    assert c[0] == pytest.approx(lienzo._a_px(d.x_entrada, 0)[0])
    assert c[-2] == pytest.approx(lienzo._a_px(d.x_salida, 0)[0])
    # no hay ningún óvalo del tamaño del círculo completo: solo el punto pequeño del centro
    for it in lienzo._items:
        if it["tipo"] == "ovalo":
            x0, y0, x1, y1 = it["c"]
            assert max(abs(x1 - x0), abs(y1 - y0)) <= 12


def test_el_centro_se_muestra_solo_si_cabe_en_la_vista(qapp):
    crit = resultado_de().estatico.critico_bishop
    lienzo = _lienzo(crit)
    # el encuadre es talud + arco: el centro (más arriba del talud) queda dentro o fuera según la geometría
    esta = lienzo.centro_a_la_vista()
    con_centro = [it for it in lienzo._items if "centro" in it["tags"]]
    assert bool(con_centro) == esta
    # un círculo cuyo centro queda lejos de la vista: sin punto, sin coordenada y sin línea de radio
    lejano = SimpleNamespace(circulo=Circulo(15.0, 400.0, 405.0), discretizacion=crit.discretizacion,
                             fellenius=None, bishop=None)
    l2 = _lienzo(lejano)
    assert not l2.centro_a_la_vista()
    assert not [it for it in l2._items if "centro" in it["tags"]]
    assert not [it for it in l2._items if it["tipo"] == "linea" and it.get("dash") == (5, 4)]


def test_el_encuadre_ignora_el_centro_lejano(qapp):
    crit = resultado_de().estatico.critico_bishop
    base = _lienzo(None)
    sin_analisis = base._caja_vista()
    d = crit.discretizacion
    lejano = SimpleNamespace(circulo=Circulo(15.0, 400.0, 405.0), discretizacion=d, fellenius=None, bishop=None)
    cerca = SimpleNamespace(circulo=Circulo(15.0, 18.0, 18.0), discretizacion=d, fellenius=None, bishop=None)
    l_lejos, l_cerca = _lienzo(lejano), _lienzo(cerca)
    caja_lejos, caja_cerca = l_lejos._caja_vista(), l_cerca._caja_vista()
    # el centro (y = 400) no entra en la caja de la vista, que sigue siendo talud + arco
    assert caja_lejos[3] < 100
    assert caja_lejos[3] == pytest.approx(sin_analisis[3])
    assert caja_lejos[1] <= sin_analisis[1] and caja_cerca[3] < 100
    xe, xs = d.x_entrada, d.x_salida
    assert caja_lejos[0] <= xe and caja_lejos[2] >= xs


def test_la_masa_y_el_arco_quedan_dentro_de_la_vista(qapp):
    crit = resultado_de().estatico.critico_bishop
    lienzo = _lienzo(crit)
    arco = next(it for it in lienzo._items if "arco" in it["tags"])["c"]
    xs, ys = arco[0::2], arco[1::2]
    assert min(xs) >= 0 and max(xs) <= lienzo.width() and min(ys) >= 0 and max(ys) <= lienzo.height()


def _rects_texto(lienzo):
    out = []
    for it in lienzo._items:
        if it["tipo"] == "texto":
            c = lienzo._caja_texto(it)
            out.append((it["text"], (c.left(), c.top(), c.right(), c.bottom())))
    return out


def test_las_etiquetas_de_estrato_y_carga_no_se_superponen(qapp):
    p = proyecto_de()
    lienzo = LienzoModelo(Documento(p))
    lienzo.resize(1100, 600)
    lienzo.show()
    lienzo.ajustar_vista()
    rects = [(t, r) for t, r in _rects_texto(lienzo) if t.startswith(("Estrato", "P =", "q ="))]
    assert any(t.startswith("P =") for t, _ in rects) and any(t.startswith("q =") for t, _ in rects)
    for i, (ta, ra) in enumerate(rects):
        for tb, rb in rects[i + 1:]:
            assert not choca(ra, rb), (ta, tb)


def test_las_etiquetas_no_tapan_la_leyenda_de_materiales(qapp):
    p = proyecto_ejemplo()
    lienzo = LienzoModelo(Documento(p))
    lienzo.resize(700, 400)
    lienzo.show()
    lienzo.ajustar_vista()
    rect_leyenda, _ = lienzo._geometria_leyenda(p)
    for t, r in _rects_texto(lienzo):
        if t.startswith(("Estrato", "P =", "q =")):
            assert not choca(r, rect_leyenda), t


def test_estrato_sin_espacio_omite_la_etiqueta(qapp):
    p = proyecto_ejemplo()
    lienzo = LienzoModelo(Documento(p))
    lienzo.resize(300, 120)                      # lienzo diminuto: ninguna etiqueta cabe
    lienzo.show()
    lienzo.ajustar_vista()
    assert not [t for t, _ in _rects_texto(lienzo) if t.startswith("Estrato")]
