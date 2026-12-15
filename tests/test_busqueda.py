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


# --- Revisión: avance y cancelación en el refinamiento, grilla propuesta robusta, aviso de borde ---

from taludes.motor import Modelo, Material, Polilinea  # noqa: E402


def test_cancelar_tras_la_grilla_principal_no_refina():
    llamadas = []

    def progreso(f):
        llamadas.append(f)
        return len(llamadas) < 16          # la 16.ª llamada es la del último centro de la grilla principal
    r = buscar(ACADS_1A["modelo"], G, T, OpcionesBusqueda(), progreso)
    assert len(llamadas) == 16
    assert r.cancelada and r.evaluados == 16 * 4


def test_progreso_incluye_el_refinamiento_y_termina_en_uno():
    llamadas = []
    r = buscar(ACADS_1C["modelo"], G, T, OpcionesBusqueda(), lambda f: llamadas.append(f) or True)
    assert not r.cancelada
    assert len(llamadas) > 16                                   # hubo llamadas durante el refinamiento
    assert all(a <= b for a, b in zip(llamadas, llamadas[1:]))
    assert llamadas[15] < 1.0 and llamadas[-1] == 1.0


def test_cancelar_durante_el_refinamiento_devuelve_lo_mejor():
    n = []

    def progreso(f):
        n.append(f)
        return len(n) < 20                 # 16 de la grilla + 4 del refinamiento
    r = buscar(ACADS_1A["modelo"], G, T, OpcionesBusqueda(), progreso)
    assert r.cancelada and len(n) == 20
    assert 16 * 4 < r.evaluados < 16 * 4 + 125


def test_refinamiento_usa_5x5_centros_y_5_tangencias():
    # Los críticos de Fellenius y Bishop coinciden en esta grilla: se refina una sola vez (ver test siguiente).
    r = buscar(ACADS_1A["modelo"], G, T)
    assert r.evaluados == 16 * 4 + 5 * 5 * 5


def test_critico_comun_se_refina_una_vez():
    sin = buscar(ACADS_1A["modelo"], G, T, SIN_REFINAR)
    assert sin.critico_fellenius.circulo == sin.critico_bishop.circulo
    con = buscar(ACADS_1A["modelo"], G, T)
    # 125 círculos de refinamiento; el centro de la grilla fina se reevalúa (es el propio crítico) y se cuenta.
    assert con.evaluados == sin.evaluados + 125


@pytest.mark.parametrize("sup, y_fondo", [
    (((0, 10), (50, 10)), 9.9),
    (((0, 10), (100, 10), (102, 11), (200, 11)), 9.5),
])
def test_grilla_propuesta_no_falla_en_terrenos_planos_o_suaves(sup, y_fondo):
    modelo = Modelo(Polilinea(sup), (Material("s", 18.0, 18.0, 5.0, 25.0),), y_fondo=y_fondo, gamma_w=9.81)
    g, t = grilla_propuesta(modelo)
    assert t.y_min <= t.y_max and t.y_min > y_fondo
    r = buscar(modelo, g, t, OpcionesBusqueda(refinar=False))
    assert r.evaluados >= 1


def test_grilla_propuesta_con_fondo_pegado_al_pie():
    base = ACADS_1A["modelo"]
    modelo = Modelo(base.superficie, base.materiales, y_fondo=24.99, gamma_w=base.gamma_w)
    g, t = grilla_propuesta(modelo)
    assert t.y_min > 24.99
    r = buscar(modelo, g, t)
    assert r.critico_bishop.bishop.fs == pytest.approx(0.993, rel=0.002)


def test_critico_en_el_borde_genera_aviso():
    g = GrillaCentros(32, 44, 40, 52, 4, 4)         # el crítico (xc = 32) queda en el borde izquierdo
    r = buscar(ACADS_1A["modelo"], g, T, SIN_REFINAR)
    assert r.critico_bishop.circulo.xc == 32
    av = [a for a in r.avisos if a.codigo == "critico_en_borde"]
    assert len(av) == 2                              # uno por método
    assert any("Bishop" in a.mensaje and "izquierdo" in a.mensaje for a in av)
    assert any("Fellenius" in a.mensaje for a in av)


def test_critico_interior_no_genera_aviso():
    r = buscar(ACADS_1A["modelo"], G, T, SIN_REFINAR)
    assert not [a for a in r.avisos if a.codigo == "critico_en_borde"]


def test_busqueda_con_todos_los_metodos_guarda_un_critico_y_un_mapa_por_metodo():
    from taludes.motor import METODOS
    claves = tuple(c for c, _ in METODOS)
    r = buscar(ACADS_1C["modelo"], G, T, OpcionesBusqueda(refinar=False, metodos=claves))
    assert set(r.criticos) == set(claves)
    for m in claves:
        valores = [c.valor(m) for c in r.mapa if c.valor(m) is not None]
        assert r.critico(m).resultado(m).fs == pytest.approx(min(valores))
        assert set(r.mapa[0].fs) == set(claves)


def test_los_metodos_elegidos_no_cambian_fellenius_ni_bishop():
    base = buscar(ACADS_1C["modelo"], G, T, OpcionesBusqueda())
    todos = buscar(ACADS_1C["modelo"], G, T, OpcionesBusqueda(metodos=("bishop", "mp", "fellenius")))
    assert todos.critico("bishop").bishop.fs == base.critico_bishop.bishop.fs
    assert todos.critico("fellenius").fellenius.fs == base.critico_fellenius.fellenius.fs
    assert todos.mapa[3].fs_bishop == base.mapa[3].fs_bishop
    assert "mp" not in base.criticos


def test_solo_los_elegidos_y_borde_por_metodo():
    r = buscar(ACADS_1A["modelo"], G, T, OpcionesBusqueda(refinar=False, metodos=("mp",)))
    assert set(r.criticos) == {"mp"} and r.critico_bishop is None
    for a in r.avisos:
        assert "Morgenstern-Price" in a.mensaje
