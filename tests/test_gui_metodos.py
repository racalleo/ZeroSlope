"""Interfaz con los cinco métodos: casillas del modo Análisis y modo Resultados según los métodos calculados."""

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QEvent, Qt  # noqa: E402

from taludes import calculo  # noqa: E402
from taludes.documento import Documento  # noqa: E402
from taludes.gui.app import App, crear_aplicacion  # noqa: E402
from taludes.gui.panel_resultados import COLUMNAS_DOVELAS, COLUMNAS_EXTRA, encabezados_dovelas  # noqa: E402
from taludes.proyecto import proyecto_ejemplo  # noqa: E402

GRILLA = {"x_min": 5, "x_max": 25, "y_min": 14, "y_max": 24, "nx": 3, "ny": 3}
TANG = {"y_min": -6, "y_max": 4, "pasos": 3}
TODOS = ["bishop", "fellenius", "janbu", "spencer", "mp"]


def _proyecto(metodos):
    p = proyecto_ejemplo()
    p.poner_sismo_dato("zona", "IV")
    p.poner_analisis(grilla=GRILLA, tangencias=TANG, refinar=False, metodos=metodos)
    return p


@pytest.fixture(scope="module")
def resultado_todos():
    return calculo.ejecutar(_proyecto(TODOS))


@pytest.fixture(scope="session")
def qapp():
    return crear_aplicacion()


@pytest.fixture
def ventana(qapp):
    w = App(Documento(_proyecto(["bishop", "mp"])))
    w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    w.show()
    qapp.processEvents()
    yield w
    w._preguntar = lambda *a, **k: True
    w.close()
    w.deleteLater()
    qapp.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    qapp.processEvents()


def test_casillas_reflejan_el_proyecto_y_lo_cambian(ventana):
    a = ventana.panel_analisis
    assert {k for k, c in a.casillas_metodos.items() if c.isChecked()} == {"bishop", "mp"}
    assert not a.combo_variante.isEnabled()                       # sin Fellenius no hay variante que elegir
    a.casillas_metodos["janbu"].setChecked(True)
    a.casillas_metodos["janbu"].clicked.emit()
    assert ventana.documento.proyecto.analisis["metodos"] == ["bishop", "janbu", "mp"]
    a.casillas_metodos["fellenius"].setChecked(True)
    a.casillas_metodos["fellenius"].clicked.emit()
    assert a.combo_variante.isEnabled()


def test_no_se_puede_desmarcar_el_ultimo_metodo(ventana):
    a = ventana.panel_analisis
    mensajes = []
    a.mensaje = mensajes.append
    for clave in ("bishop", "mp"):
        a.casillas_metodos[clave].setChecked(False)
        a.casillas_metodos[clave].clicked.emit()
    assert ventana.documento.proyecto.analisis["metodos"] == ["mp"]
    assert a.casillas_metodos["mp"].isChecked() and mensajes and "al menos un método" in mensajes[-1]


def test_resultados_con_los_cinco_metodos(ventana, resultado_todos):
    ventana.documento.poner_resultado(resultado_todos)
    r = ventana.panel_resultados
    assert [r.combo_metodo.itemData(i) for i in range(r.combo_metodo.count())] == TODOS
    t = r.tabla_resumen
    assert t.rowCount() == 10
    assert {t.item(i, 1).text() for i in range(10)} == {"Bishop simplificado", "Fellenius", "Janbu corregido",
                                                         "Spencer", "Morgenstern-Price"}
    assert set(r.tarjetas["estatico"].lineas) == set(TODOS)
    assert "Spencer" in r.etiqueta_datos.text()


def test_resultados_solo_los_elegidos(ventana):
    res = calculo.ejecutar(_proyecto(["mp"]))
    ventana.documento.poner_resultado(res)
    r = ventana.panel_resultados
    assert [r.combo_metodo.itemData(i) for i in range(r.combo_metodo.count())] == ["mp"]
    assert r.tabla_resumen.rowCount() == 2 and list(r.tarjetas["estatico"].lineas) == ["mp"]
    assert "Fellenius" not in r.etiqueta_datos.text()
    ventana.documento.poner_resultado(None)


@pytest.mark.parametrize("metodo", ["bishop", "fellenius", "janbu", "spencer", "mp"])
def test_tabla_de_dovelas_por_metodo(ventana, resultado_todos, metodo):
    ventana.documento.poner_resultado(resultado_todos)
    r = ventana.panel_resultados
    c = r.combo_metodo
    c.setCurrentIndex(c.findData(metodo))
    c.activated.emit(c.currentIndex())
    extra = len(COLUMNAS_EXTRA.get(metodo, ()))
    assert r.tabla_dovelas.columnCount() == len(COLUMNAS_DOVELAS) + extra == r.tabla_totales.columnCount()
    cab = [r.tabla_dovelas.horizontalHeaderItem(i).text() for i in range(r.tabla_dovelas.columnCount())]
    assert cab[len(COLUMNAS_DOVELAS):] == encabezados_dovelas("tonf", metodo)[len(COLUMNAS_DOVELAS):]
    assert len(cab[len(COLUMNAS_DOVELAS):]) == extra
    n_col = len(COLUMNAS_DOVELAS)
    if extra:
        assert r.tabla_dovelas.item(0, n_col).text() not in ("", "-")
    texto = r.etiqueta_dovelas.text()
    if metodo in ("spencer", "mp"):
        crit = r.documento.resultado.estatico.critico(metodo).resultado(metodo)
        assert f"λ = <b>{crit.lam:.3f}</b>" in texto
    if metodo == "janbu":
        assert "f<sub>0</sub>" in texto
    ventana.documento.poner_resultado(None)


def test_el_mapa_usa_el_metodo_elegido(ventana, resultado_todos):
    ventana.documento.poner_resultado(resultado_todos)
    r = ventana.panel_resultados
    c = r.combo_metodo
    c.setCurrentIndex(c.findData("spencer"))
    c.activated.emit(c.currentIndex())
    assert r.lienzo_mapa.metodo == "spencer"
    vals = [m.valor("spencer") for m in r.lienzo_mapa.mapa if m.valor("spencer") is not None]
    assert r.lienzo_mapa.rango()[0] == min(vals)
