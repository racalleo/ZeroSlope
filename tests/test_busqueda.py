import pytest
from casos_geometria import ACADS_1A, ACADS_1C
from taludes.motor import Circulo, analizar_circulo
from taludes.motor.busqueda import GrillaCentros, OpcionesBusqueda, Tangencias, buscar

G = GrillaCentros(28, 40, 40, 52, 4, 4)
T = Tangencias(21, 27, 4)
SIN_REFINAR = OpcionesBusqueda(refinar=False)


def test_el_critico_es_el_minimo_de_la_fuerza_bruta():
    r = buscar(ACADS_1A["modelo"], G, T, SIN_REFINAR)
    fs = []
    for xc, yc in G.centros():
        for yt in T.niveles():
            a = analizar_circulo(ACADS_1A["modelo"], Circulo(xc, yc, yc - yt))
            if a.bishop is not None and a.bishop.fs is not None:
                fs.append(a.bishop.fs)
    assert r.critico_bishop.bishop.fs == pytest.approx(min(fs))
    assert r.evaluados == 16 * 4


def test_cada_metodo_guarda_su_propio_critico():
    r = buscar(ACADS_1C["modelo"], G, T, SIN_REFINAR)
    assert r.critico_fellenius.fellenius.fs == min(c.fs_fellenius for c in r.mapa if c.fs_fellenius is not None)
    assert r.critico_bishop.bishop.fs == min(c.fs_bishop for c in r.mapa if c.fs_bishop is not None)


def test_refinar_nunca_empeora():
    a = buscar(ACADS_1A["modelo"], G, T, SIN_REFINAR).critico_bishop.bishop.fs
    b = buscar(ACADS_1A["modelo"], G, T).critico_bishop.bishop.fs
    assert b <= a


def test_grilla_sin_circulos_validos():
    r = buscar(ACADS_1A["modelo"], GrillaCentros(25, 30, 10, 15, 3, 3), Tangencias(5, 9, 3))
    assert r.critico_bishop is None and r.critico_fellenius is None and r.validos == 0
    assert sum(r.descartados.values()) >= 1


def test_cancelar_devuelve_lo_mejor_hasta_ahi():
    llamadas = []

    def progreso(f):
        llamadas.append(f)
        return len(llamadas) < 3
    r = buscar(ACADS_1A["modelo"], G, T, SIN_REFINAR, progreso)
    assert r.cancelada and len(llamadas) == 3
    assert r.evaluados == 3 * 4


def test_grilla_de_un_punto_y_un_paso():
    g, t = GrillaCentros(34, 34, 46, 46, 1, 1), Tangencias(24, 24, 1)
    r = buscar(ACADS_1A["modelo"], g, t, SIN_REFINAR)
    assert r.evaluados == 1
    assert r.critico_bishop.circulo == Circulo(34, 46, 22)
    refinado = buscar(ACADS_1A["modelo"], g, t)
    assert refinado.critico_bishop.bishop.fs <= r.critico_bishop.bishop.fs


def test_filtro_de_profundidad():
    r = buscar(ACADS_1A["modelo"], G, T, OpcionesBusqueda(refinar=False, profundidad_min=50.0))
    assert r.validos == 0 and r.descartados.get("muy superficial", 0) > 0


from casos_geometria import YAMAGAMI  # noqa: E402
from taludes.motor.busqueda import circulo_por_punto, grilla_propuesta  # noqa: E402


@pytest.mark.parametrize("caso, slide", [(ACADS_1A, 0.987), (ACADS_1C, 1.405), (YAMAGAMI, 1.344)])
def test_grilla_propuesta_encuentra_el_critico(caso, slide):
    g, t = grilla_propuesta(caso["modelo"])
    r = buscar(caso["modelo"], g, t)
    assert r.critico_bishop.bishop.fs == pytest.approx(slide, rel=0.03)


def test_circulo_por_punto():
    assert circulo_por_punto(0, 0, 3, 4) == Circulo(0, 0, 5.0)
    with pytest.raises(ValueError):
        circulo_por_punto(1, 1, 1, 1)
