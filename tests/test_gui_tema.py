"""Fase 9, T1: tema claro y oscuro en vivo (Qt real, sin mostrar en pantalla; nunca QT_QPA_PLATFORM=offscreen)."""

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QEvent, Qt  # noqa: E402
from PySide6.QtGui import QImage  # noqa: E402

from casos_memoria import proyecto_de, resultado_de  # noqa: E402
from taludes import configuracion  # noqa: E402
from taludes.documento import Documento  # noqa: E402
from taludes.gui import estilo, figuras, tema  # noqa: E402
from taludes.gui.app import App, crear_aplicacion  # noqa: E402
from taludes.proyecto import proyecto_ejemplo  # noqa: E402


@pytest.fixture(scope="session")
def qapp():
    app = crear_aplicacion()
    yield app
    estilo.aplicar_tema(app, tema.CLARO)


@pytest.fixture
def ventana(qapp):
    estilo.aplicar_tema(qapp, tema.actual())
    w = App(Documento(proyecto_ejemplo()))
    w._mostrar_datos = lambda: None
    w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    w.show()
    qapp.processEvents()
    yield w
    w._preguntar = lambda *a, **k: True
    w.close()
    w.deleteLater()
    qapp.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    qapp.processEvents()
    estilo.aplicar_tema(qapp, tema.CLARO)


def test_menu_ver_tema_tiene_claro_y_oscuro_excluyentes(ventana):
    assert set(ventana.acciones_tema) == {"claro", "oscuro"}
    assert ventana.acciones_tema["claro"].isChecked() and not ventana.acciones_tema["oscuro"].isChecked()
    ventana.acciones_tema["oscuro"].trigger()
    assert ventana.acciones_tema["oscuro"].isChecked() and not ventana.acciones_tema["claro"].isChecked()


def test_cambiar_el_tema_actualiza_hoja_lienzos_y_configuracion(ventana, qapp):
    assert tema.CLARO.ventana in qapp.styleSheet()
    lienzo = ventana.pestana_geometria.editor.lienzo
    assert lienzo.tema is tema.CLARO
    ventana.acciones_tema["oscuro"].trigger()
    qapp.processEvents()
    assert tema.OSCURO.ventana in qapp.styleSheet() and tema.CLARO.ventana not in qapp.styleSheet()
    assert lienzo.tema is tema.OSCURO
    # el lienzo se redibujó con los colores del tema oscuro
    colores = {it.get("fill") for it in lienzo._items}
    assert tema.OSCURO.cuadricula_eje in colores or tema.OSCURO.rotulo_eje in colores
    assert tema.CLARO.cuadricula not in colores
    assert configuracion.cargar()["tema"] == "oscuro"
    ventana.acciones_tema["claro"].trigger()
    assert configuracion.cargar()["tema"] == "claro" and lienzo.tema is tema.CLARO


def test_tema_oscuro_pinta_el_lienzo_oscuro(ventana, qapp):
    ventana.acciones_tema["oscuro"].trigger()
    qapp.processEvents()
    img = ventana.pestana_geometria.editor.lienzo.grab().toImage()
    assert img.pixelColor(2, 2).name() == tema.OSCURO.lienzo


def test_los_lienzos_de_analisis_y_resultados_siguen_al_tema(ventana, qapp):
    ventana.acciones_tema["oscuro"].trigger()
    qapp.processEvents()
    assert ventana.pestana_analisis.lienzo.tema is tema.OSCURO
    assert ventana.pestana_resultados.lienzo_circulo.tema is tema.OSCURO
    assert ventana.pestana_resultados.lienzo_mapa.tema is tema.OSCURO
    assert ventana.pestana_materiales.lienzo.tema is tema.OSCURO


def test_figuras_de_memoria_salen_claras_con_la_ventana_en_oscuro(ventana, qapp, tmp_path):
    ventana.acciones_tema["oscuro"].trigger()
    qapp.processEvents()
    figs = figuras.generar_figuras(proyecto_de(), resultado_de(), str(tmp_path))
    for clave in ("modelo", "critico_estatico_bishop", "mapa_estatico_bishop"):
        img = QImage(figs[clave])
        assert img.pixelColor(2, 2).name() == "#ffffff", clave
    assert tema.actual() is tema.OSCURO            # y la pantalla sigue en oscuro


def test_guardar_imagen_sale_clara_y_la_pantalla_vuelve_a_oscuro(ventana, qapp, tmp_path):
    ventana.acciones_tema["oscuro"].trigger()
    lienzo = ventana.pestana_geometria.editor.lienzo
    ruta = str(tmp_path / "x.png")
    lienzo.exportar_png(ruta)
    assert QImage(ruta).pixelColor(2, 2).name() == "#ffffff"
    assert lienzo.tema_fijo is None and lienzo.tema is tema.OSCURO


def test_arranque_aplica_el_tema_guardado(qapp):
    configuracion.guardar({"tema": "oscuro"})
    crear_aplicacion()
    assert tema.actual() is tema.OSCURO and tema.OSCURO.ventana in qapp.styleSheet()
    estilo.aplicar_tema(qapp, tema.poner("claro"))


def test_la_hoja_de_estilo_se_genera_desde_el_tema():
    h = estilo.hoja_estilo(tema.OSCURO)
    assert tema.OSCURO.campo in h and "flecha_claro.svg" in h
    assert "flecha.svg" in estilo.hoja_estilo(tema.CLARO)
