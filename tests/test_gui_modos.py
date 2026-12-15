"""Modo Resultados, ventanas de resultados y ventana de la memoria."""

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QEvent, Qt  # noqa: E402

from taludes import calculo  # noqa: E402
from taludes.documento import Documento  # noqa: E402
from taludes.gui.app import App, crear_aplicacion  # noqa: E402
from taludes.proyecto import proyecto_ejemplo  # noqa: E402

GRILLA = {"x_min": 14.0, "x_max": 26.0, "nx": 3, "y_min": 14.0, "y_max": 26.0, "ny": 3}
TANGENCIAS = {"y_min": -4.0, "y_max": 1.0, "pasos": 3}


@pytest.fixture(scope="session")
def qapp():
    return crear_aplicacion()


def _proyecto():
    p = proyecto_ejemplo()
    p.poner_sismo_dato("zona", "V")
    p.poner_sismo_dato("perfil", "D")
    p.poner_analisis(grilla=GRILLA, tangencias=TANGENCIAS, refinar=False)
    return p


@pytest.fixture(scope="module")
def resultado():
    return calculo.ejecutar(_proyecto())


@pytest.fixture
def ventana(qapp, resultado):
    w = App(Documento(_proyecto()))
    w._mostrar_datos = lambda: None
    w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    w.show()
    qapp.processEvents()
    w.documento.poner_resultado(resultado)
    yield w
    w._preguntar = lambda *a, **k: True
    w.close()
    w.deleteLater()
    qapp.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    qapp.processEvents()


def test_menu_resultados_cambia_la_vista(ventana):
    r = ventana.panel_resultados
    ventana.acciones["ver_mapa"].trigger()
    assert ventana.modo == "resultados" and r.vista.currentWidget() is r.lienzo_mapa
    ventana.acciones["ver_circulo"].trigger()
    assert r.vista.currentWidget() is r.lienzo_circulo
    ventana.acciones["ver_modelo"].trigger()
    assert ventana.modo == "modelo"


def test_el_resumen_tiene_las_cuatro_filas_en_su_ventana(ventana, qapp):
    ventana.acciones["resumen"].trigger()
    qapp.processEvents()
    r = ventana.panel_resultados
    assert r.ventana_resumen.isVisible() and r.tabla_resumen.rowCount() == 4
    assert r.tabla_resumen.window() is r.ventana_resumen and "evaluados" in r.caja_busqueda.text()
    r.ventana_resumen.close()


def test_la_tabla_de_dovelas_se_puede_redimensionar_y_sigue_al_modo(ventana, qapp):
    ventana.acciones["dovelas"].trigger()
    qapp.processEvents()
    r = ventana.panel_resultados
    w = r.ventana_dovelas
    assert w.isVisible() and not w.isModal() and r.tabla_dovelas.rowCount() > 0 and r.tabla_totales.rowCount() == 1
    w.resize(700, 400)
    assert w.width() == 700
    assert ventana.poner_modo("modelo") and w.isVisible()        # no bloquea el trabajo
    w.close()


def test_guardar_imagen_guarda_la_vista_que_se_ve(ventana, tmp_path):
    r = ventana.panel_resultados
    nombres = []
    for vista, archivo in (("circulo", "c.png"), ("mapa", "m")):
        ventana.ver_resultados(vista)
        r._pedir_guardar = lambda padre, titulo, filtro, inicial="", ruta=str(tmp_path / archivo): (
            nombres.append(inicial) or ruta)
        ventana.acciones["imagen"].trigger()
    assert (tmp_path / "c.png").stat().st_size > 0 and (tmp_path / "m.png").stat().st_size > 0
    assert len(nombres) == 2 and nombres[0] != nombres[1]


def test_memoria_es_una_ventana_con_cerrar_y_cambios_en_vivo(ventana):
    d = ventana.dialogo_memoria
    d.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    d.elegir(1)
    d.show()
    assert not ventana.documento.en_grupo                        # sin transacción: los cambios quedan
    ventana.documento.editar("Dato", lambda p: p.poner_dato("codigo", "X-1"))
    d.boton_aceptar.click()
    assert not d.isVisible() and ventana.documento.proyecto.datos["codigo"] == "X-1"
    assert ventana.documento.resultado is not None
