"""Fase 9, T6: sistemas de unidades de presentación (tonf, kN, kgf)."""

import copy

import pytest

from casos_memoria import proyecto_de, resultado_de
from taludes import calculo, memoria, unidades
from taludes.documento import Documento
from taludes.proyecto import Proyecto, proyecto_ejemplo


def test_factores_exactos():
    assert unidades.convertir(1.0, "fuerza", "kN") == 9.80665
    assert unidades.convertir(1.0, "presion", "kgf") == 1000.0
    assert unidades.convertir(1.8, "peso_unitario", "kN") == pytest.approx(17.651970)
    assert unidades.convertir(98.0665, "fuerza", "kN", "a_interna") == 10.0


def test_identidad_en_tonf():
    for m in unidades.MAGNITUDES:
        assert unidades.convertir(1.2345678, m, "tonf") == 1.2345678
        assert unidades.convertir(1.2345678, m, "tonf", "a_interna") == 1.2345678


@pytest.mark.parametrize("sis", ["kN", "kgf"])
@pytest.mark.parametrize("v", [0.0, 0.1, 1.8, 10.0, 123.456789])
def test_ida_y_vuelta(sis, v):
    ida = unidades.convertir(v, "fuerza", sis)
    assert unidades.convertir(ida, "fuerza", sis, "a_interna") == pytest.approx(v, abs=1e-9, rel=1e-9)


def test_etiquetas():
    assert unidades.etiqueta("presion", "kN") == "kPa"
    assert unidades.etiqueta("fuerza", "kgf") == "kgf/m"
    assert unidades.etiqueta("peso_unitario", "tonf", latex=True) == "tonf/m$^3$"
    with pytest.raises(ValueError):
        unidades.etiqueta("fuerza", "lb")


def test_proyecto_guarda_unidades_y_cambiar_no_altera_datos():
    p = proyecto_ejemplo()
    antes = copy.deepcopy(p.a_dict())
    p.poner_unidades("kN")
    assert Proyecto.desde_dict(p.a_dict()).unidades == "kN"
    p.poner_unidades("tonf")
    assert p.a_dict() == antes                    # ida y vuelta sin deriva
    with pytest.raises(ValueError):
        p.poner_unidades("psi")


def test_cambiar_unidades_no_invalida_resultado_y_se_deshace():
    d = Documento(proyecto_ejemplo())
    d.poner_resultado(object())
    d.editar("u", lambda p: p.poner_unidades("kgf"))
    assert d.resultado is not None
    d.deshacer()
    assert d.proyecto.unidades == "tonf"


def test_calculo_independiente_del_sistema():
    a, b = proyecto_de("CE.020"), proyecto_de("CE.020")
    b.poner_unidades("kN")
    ra, rb = calculo.ejecutar(a), calculo.ejecutar(b)
    assert ra.estatico.verificacion_bishop.fs is not None
    assert ra.estatico.verificacion_bishop.fs == rb.estatico.verificacion_bishop.fs


def test_memoria_en_kn():
    p, r = proyecto_de("NEC"), resultado_de("NEC")
    p.poner_unidades("kN")
    texto = memoria.sec_datos(p, r, {})
    assert "kN/m" in texto and "kPa" in texto and "tonf/m" not in texto
    assert "196.133" in texto                     # P = 20 tonf = 196.133 kN
    assert "tonf" not in memoria.anexos(p, r)
    assert "kN" in memoria.sec_general(p, r)


@pytest.fixture(scope="module")
def qapp():
    from taludes.gui.app import crear_aplicacion
    return crear_aplicacion()


def test_gui_boton_unidades_y_edicion_en_kn(qapp):
    from PySide6.QtCore import Qt
    from taludes.gui.app import App
    w = App(Documento(proyecto_ejemplo()))
    w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    w.show()
    qapp.processEvents()
    assert w.boton_unidades.text() == "tonf, m"
    w.poner_unidades("kN")
    qapp.processEvents()
    assert w.boton_unidades.text() == "kN, m"
    g = w.pestana_geometria
    assert "kN/m" in g.tabla_puntuales.horizontalHeaderItem(1).text()
    # editar P = 98.0665 kN guarda 10.0 tonf
    g.agregar_carga("puntual")
    n = len(w.documento.proyecto.cargas_puntuales) - 1
    g.tabla_puntuales.item(n, 1).setText("98.0665")
    assert w.documento.proyecto.cargas_puntuales[n]["P"] == 10.0
    w.poner_unidades("tonf")
    assert g.tabla_puntuales.item(n, 1).text() == "10"
    w._preguntar = lambda *a, **k: True
    w.close()
