import math
import pytest
from casos_geometria import ACADS_1C
from taludes.motor import Circulo, Material, Modelo, discretizar
from taludes.motor.geometria import Polilinea

def area_y_xcg_masa(sup_pts, xc, yc, R, x_e, x_s, n=20000):
    """Área y x del centroide de la masa deslizante con un polígono fino (shoelace): método independiente."""
    sup = Polilinea(sup_pts)
    xs = [x_e + (x_s - x_e) * i / n for i in range(n + 1)]
    arriba = [(x, sup.y_en(x)) for x in xs]
    abajo = [(x, yc - math.sqrt(max(R * R - (x - xc) ** 2, 0))) for x in reversed(xs)]
    pol = arriba + abajo
    a = cx = 0.0
    for (x1, y1), (x2, y2) in zip(pol, pol[1:] + pol[:1]):
        cr = x1 * y2 - x2 * y1
        a += cr
        cx += (x1 + x2) * cr
    return abs(a) / 2, cx / (3 * a)

SUP = ((0, 0), (10, 0), (20, 10), (40, 10))
ARCILLA = Material("arcilla", 2.0, 2.0, 3.0, 0.0)

def test_peso_total_igual_al_area_exacta():
    m = Modelo(Polilinea(SUP), (ARCILLA,), y_fondo=-20)
    circ = Circulo(8.0, 18.0, 19.0)
    d = discretizar(m, circ, n=400)
    assert d.valida
    area, _ = area_y_xcg_masa(SUP, 8.0, 18.0, 19.0, d.x_entrada, d.x_salida)
    assert sum(dv.W for dv in d.dovelas) == pytest.approx(2.0 * area, rel=1e-3)

def test_fs_phi_cero_igual_a_la_solucion_analitica():
    from taludes.motor import fellenius
    m = Modelo(Polilinea(SUP), (ARCILLA,), y_fondo=-20)
    xc, yc, R = 8.0, 18.0, 19.0
    d = discretizar(m, Circulo(xc, yc, R), n=400)
    area, xcg = area_y_xcg_masa(SUP, xc, yc, R, d.x_entrada, d.x_salida)
    ang = lambda x: math.atan2(x - xc, yc - (yc - math.sqrt(R * R - (x - xc) ** 2)))
    largo_arco = R * (ang(d.x_salida) - ang(d.x_entrada))
    fs_exacto = 3.0 * largo_arco * R / (2.0 * area * abs(xcg - xc))
    assert fellenius(d.dovelas, R).fs == pytest.approx(fs_exacto, rel=1e-3)

def test_estratos_horizontales_y_nivel_freatico():
    # Terreno plano en y=10; contacto en y=6; NF en y=8; círculo centro (0, 14), R=10 -> masa entre x=-9.165 y x=9.165
    sup = Polilinea(((-20, 10), (20, 10)))
    arriba = Material("arriba", 1.6, 1.9, 1.0, 30.0)
    abajo = Material("abajo", 1.7, 2.0, 2.0, 20.0)
    m = Modelo(sup, (arriba, abajo), y_fondo=-10, contactos=(Polilinea(((-20, 6), (20, 6))),),
               nivel_freatico=Polilinea(((-20, 8), (20, 8))))
    d = discretizar(m, Circulo(0.0, 14.0, 10.0), n=400)
    seg = lambda h: (lambda dd: 100 * math.acos(dd / 10) - dd * math.sqrt(100 - dd * dd))(14 - h)   # área bajo y=h
    esperado = 1.6 * (seg(10) - seg(8)) + 1.9 * (seg(8) - seg(6)) + 2.0 * seg(6)
    assert sum(dv.W for dv in d.dovelas) == pytest.approx(esperado, rel=1e-3)
    central = min(d.dovelas, key=lambda dv: abs(dv.alfa))
    assert (central.c, central.phi) == (2.0, 20.0)                   # base en y≈4, estrato de abajo
    assert central.u == pytest.approx(1.0 * (8 - 4), abs=0.01)

def test_nivel_freatico_sobre_el_terreno_se_recorta():
    sup = Polilinea(((-20, 10), (20, 10)))
    m = Modelo(sup, (ARCILLA,), y_fondo=-10, nivel_freatico=Polilinea(((-20, 12), (20, 12))))
    central = min(discretizar(m, Circulo(0.0, 14.0, 10.0)).dovelas, key=lambda dv: abs(dv.alfa))
    assert central.u == pytest.approx(10 - 4, abs=0.01)              # con min(nf, g) = 10, no 12

def point_in_polygon(x, y, pol):
    dentro = False
    for (x1, y1), (x2, y2) in zip(pol, pol[1:] + pol[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            dentro = not dentro
    return dentro

SUELO1 = [(30, 25), (50, 35), (70, 35), (70, 31), (54, 31), (50, 29), (40, 27)]
SUELO2 = [(40, 27), (50, 29), (54, 31), (70, 31), (70, 24), (52, 24)]

def test_acads_1c_material_de_la_base_segun_los_poligonos_del_manual():
    d = discretizar(ACADS_1C["modelo"], Circulo(38.0, 45.0, 21.0))
    assert d.valida
    for dv, x0, x1 in zip(d.dovelas, d.bordes, d.bordes[1:]):
        xm = (x0 + x1) / 2
        ym = 45.0 - math.sqrt(21.0 ** 2 - (x0 - 38) ** 2) / 2 - math.sqrt(21.0 ** 2 - (x1 - 38) ** 2) / 2
        if point_in_polygon(xm, ym + 1e-6, SUELO1):
            assert dv.c == 0.0
        elif point_in_polygon(xm, ym + 1e-6, SUELO2):
            assert dv.c == 5.3
        else:
            assert dv.c == 7.2

def test_circulo_que_no_corta_el_terreno():
    d = discretizar(Modelo(Polilinea(SUP), (ARCILLA,), y_fondo=-20), Circulo(8.0, 60.0, 5.0))
    assert not d.valida and "no corta" in d.motivo and d.dovelas == ()

def test_circulo_que_sale_por_el_fondo():
    # Mismo círculo válido de arriba (entrada 1.917, salida 25.234, punto más bajo y = -1), con fondo en -0.5
    d = discretizar(Modelo(Polilinea(SUP), (ARCILLA,), y_fondo=-0.5), Circulo(8.0, 18.0, 19.0))
    assert not d.valida and "fondo" in d.motivo and d.dovelas == ()

def test_terreno_ondulado_mas_de_dos_cortes():
    sup = Polilinea(((0, 10), (10, 10), (15, 3), (20, 10), (40, 10)))
    d = discretizar(Modelo(sup, (ARCILLA,), y_fondo=-20), Circulo(15.0, 12.0, 7.0))
    assert not d.valida and "más de dos veces" in d.motivo

def test_cargas_y_carga_en_el_borde_una_sola_vez():
    from taludes.motor import CargaDistribuida, CargaPuntual
    # La masa va de x=1.917 a x=25.234. La distribuida 20-24 crea un borde en x=24, donde está la puntual.
    m = Modelo(Polilinea(SUP), (ARCILLA,), y_fondo=-20,
               cargas_puntuales=(CargaPuntual(x=24.0, P=10.0, factor=1.5), CargaPuntual(x=30.0, P=99.0)),
               cargas_distribuidas=(CargaDistribuida(x_ini=20.0, x_fin=24.0, q=2.0),))
    d = discretizar(m, Circulo(8.0, 18.0, 19.0))
    assert any(abs(b - 24.0) < 1e-9 for b in d.bordes)
    assert sum(dv.Q for dv in d.dovelas) == pytest.approx(10.0 * 1.5 + 2.0 * 4.0)   # la de x=30 queda fuera


# --- Revisión final de la fase 2 ---

def _modelo_con_carga(puntual: bool):
    from taludes.motor import CargaDistribuida, CargaPuntual
    sup = Polilinea(((0, 10), (20, 10), (40, 20), (70, 20)))
    mat = Material("suelo", 1.8, 2.0, 1.0, 25.0)
    if puntual:
        return Modelo(sup, (mat,), y_fondo=0, cargas_puntuales=(CargaPuntual(30.0, 30.0),))
    # Misma carga como distribuida muy angosta: referencia con el brazo exacto
    return Modelo(sup, (mat,), y_fondo=0, cargas_distribuidas=(CargaDistribuida(29.9999, 30.0001, 30.0 / 0.0002),))


@pytest.mark.parametrize("metodo", ["fellenius", "bishop"])
def test_carga_puntual_actua_con_su_brazo_real(metodo):
    from taludes.motor import analizar_circulo
    circ = Circulo(18.0, 35.0, 26.0)
    con_puntual = getattr(analizar_circulo(_modelo_con_carga(True), circ), metodo).fs
    referencia = getattr(analizar_circulo(_modelo_con_carga(False), circ), metodo).fs
    assert con_puntual == pytest.approx(referencia, rel=1e-3)


def test_carga_puntual_en_un_borde_se_reparte_sin_perder_carga():
    d = discretizar(_modelo_con_carga(True), Circulo(18.0, 35.0, 26.0))
    assert sum(dv.Q for dv in d.dovelas) == pytest.approx(30.0)
    assert sum(1 for dv in d.dovelas if dv.Q > 0) == 2


def test_agua_sobre_el_terreno_avisa():
    sup = Polilinea(((-20, 10), (20, 10)))
    m = Modelo(sup, (ARCILLA,), y_fondo=-10, nivel_freatico=Polilinea(((-20, 12), (20, 12))))
    d = discretizar(m, Circulo(0.0, 14.0, 10.0))
    assert [a.codigo for a in d.avisos] == ["agua_sobre_terreno"]


def test_sin_agua_sobre_el_terreno_no_avisa():
    sup = Polilinea(((-20, 10), (20, 10)))
    m = Modelo(sup, (ARCILLA,), y_fondo=-10, nivel_freatico=Polilinea(((-20, 8), (20, 8))))
    assert discretizar(m, Circulo(0.0, 14.0, 10.0)).avisos == ()


def test_circulo_que_sale_por_el_borde_lateral():
    # Corta y=10 en x=30.8 y saldría en x=45.2 > 40 (borde derecho); en x=40 el arco está en y=8.14 < 10
    d = discretizar(Modelo(Polilinea(SUP), (ARCILLA,), y_fondo=-20), Circulo(38.0, 22.0, 14.0))
    assert not d.valida and "borde lateral" in d.motivo
