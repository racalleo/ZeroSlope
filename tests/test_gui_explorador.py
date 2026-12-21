"""Explorador y paneles del modo Modelo y Análisis."""

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QEvent, Qt  # noqa: E402

from taludes.documento import Documento  # noqa: E402
from taludes.gui.app import App, crear_aplicacion  # noqa: E402
from taludes.proyecto import proyecto_ejemplo  # noqa: E402


@pytest.fixture(scope="session")
def qapp():
    return crear_aplicacion()


@pytest.fixture
def ventana(qapp):
    w = App(Documento(proyecto_ejemplo()))
    w._mostrar_datos = lambda: None
    w.abiertas = []
    w._mostrar_dialogo = w.abiertas.append                # nunca el bucle modal
    w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    w.show()
    qapp.processEvents()
    yield w
    w._preguntar = lambda *a, **k: True
    w.close()
    w.deleteLater()
    qapp.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    qapp.processEvents()


def _clic(ventana, clave):
    ex = ventana.explorador
    it = ex.elemento(clave)
    assert it is not None, clave
    ex.setCurrentItem(it)
    ex.itemClicked.emit(it, 0)


def _doble(ventana, clave):
    ex = ventana.explorador
    it = ex.elemento(clave)
    assert it is not None, clave
    ex.itemDoubleClicked.emit(it, 0)


def test_arbol_completo(ventana):
    ex = ventana.explorador
    textos = [it.text(0) for it in ex.elementos()]
    for esperado in ("Geometría", "Superficie (4 puntos)", "Contactos (1)", "Contacto 1 (2 puntos)",
                     "Nivel freático (2 puntos)", "Estratos", "Estrato 1 - Relleno", "Estrato 2 - Arcilla",
                     "Materiales", "Relleno", "Arcilla", "Cargas (0)", "Norma y sismo: NEC, permanente",
                     "Análisis: búsqueda del círculo crítico (Bishop simplificado, Morgenstern-Price)",
                     "Resultados: sin calcular"):
        assert esperado in textos
    assert not ex.elemento(("estrato", 0)).icon(0).isNull() and not ex.elemento(("material", 1)).icon(0).isNull()


def test_se_refresca_con_el_documento(ventana):
    ex = ventana.explorador
    ventana.documento.editar("Carga", lambda p: p.agregar_carga_puntual(3.0, 5.0))
    assert ex.elemento(("carga", "puntual", 0)) is not None
    assert "Cargas (1)" in [it.text(0) for it in ex.elementos()]
    ventana.documento.deshacer()
    assert ex.elemento(("carga", "puntual", 0)) is None


def test_un_clic_selecciona_en_el_dibujo_y_en_la_tabla(ventana):
    ventana.poner_modo("analisis")
    _clic(ventana, ("contacto", 0))
    assert ventana.modo == "modelo" and ventana.panel_modelo.ref_actual == ("contacto", 0)
    assert ventana.panel_modelo.tabla_puntos.rowCount() == 2
    _clic(ventana, ("superficie",))
    assert ventana.panel_modelo.tabla_puntos.rowCount() == 4
    _clic(ventana, ("estrato", 1))
    assert ventana.lienzo_modelo.estrato_sel == 1
    ventana.documento.editar("Carga", lambda p: p.agregar_carga_puntual(3.0, 5.0))
    _clic(ventana, ("carga", "puntual", 0))
    assert ventana.lienzo_modelo.sel_carga == ("puntual", 0)
    assert ventana.abiertas == []                              # un clic no abre ventanas


@pytest.mark.parametrize("clave, ventana_abierta", [
    (("estrato", 0), "estratos"), (("grupo", "estratos"), "estratos"), (("material", 1), "materiales"),
    (("grupo", "materiales"), "materiales"), (("grupo", "cargas"), "cargas"), (("norma",), "sismo")])
def test_doble_clic_abre_la_ventana(ventana, clave, ventana_abierta):
    _doble(ventana, clave)
    assert ventana.abiertas == [getattr(ventana, f"dialogo_{ventana_abierta}")]


def test_doble_clic_en_material_lo_deja_elegido(ventana):
    _doble(ventana, ("material", 1))
    assert ventana.dialogo_materiales.fila_actual() == 1


def test_doble_clic_abre_el_modo(ventana):
    _doble(ventana, ("analisis",))
    assert ventana.modo == "analisis"
    _doble(ventana, ("resultados",))                           # sin resultado: se queda y avisa
    assert ventana.modo == "analisis" and "F5" in ventana.statusBar().currentMessage()
    _doble(ventana, ("superficie",))
    assert ventana.modo == "modelo"


def test_ocultar_explorador_y_panel(ventana):
    ventana.acciones["explorador"].trigger()
    assert ventana.explorador.isHidden() and not ventana.pila_panel.isHidden()
    ventana.acciones["explorador"].trigger()
    ventana.acciones["lateral"].trigger()
    assert ventana.lateral.isHidden()
    ventana.acciones["lateral"].trigger()
    assert not ventana.lateral.isHidden() and not ventana.explorador.isHidden()


def test_cada_modo_muestra_su_panel_y_su_lienzo(ventana):
    for modo, panel, lienzo in (("analisis", ventana.panel_analisis, ventana.panel_analisis.lienzo),
                                ("modelo", ventana.panel_modelo, ventana.lienzo_modelo)):
        assert ventana.poner_modo(modo)
        assert ventana.pila_panel.currentWidget() is panel and ventana.pila_lienzo.currentWidget() is lienzo


def test_el_panel_de_analisis_tiene_calcular_cancelar_y_avance(ventana):
    a = ventana.panel_analisis
    assert a.boton_calcular.isEnabled() and not a.boton_cancelar.isEnabled() and a.barra.isHidden()
    assert a.lienzo.parent() is not a                          # el dibujo va al centro, no en el panel
    ventana.acciones["proponer"].trigger()
    assert ventana.modo == "analisis"


def test_el_explorador_cede_alto_al_panel_del_modo_y_recuerda_lo_arrastrado(ventana, qapp):
    ventana.poner_modo("analisis")
    qapp.processEvents()
    alto_analisis = ventana.lateral.sizes()[0]
    ventana.poner_modo("modelo")
    qapp.processEvents()
    alto_modelo = ventana.lateral.sizes()[0]
    assert alto_analisis < alto_modelo
    ventana.lateral.setSizes([120, sum(ventana.lateral.sizes()) - 120])
    ventana.lateral.splitterMoved.emit(120, 1)                  # el usuario arrastra el divisor
    ventana.poner_modo("analisis")
    ventana.poner_modo("modelo")
    assert abs(ventana.lateral.sizes()[0] - 120) <= 2
    assert ventana.alto_explorador["resultados"] < ventana.alto_explorador["modelo"]


def test_todo_icono_de_las_barras_tiene_tooltip_con_nombre_y_atajo(ventana):
    from PySide6.QtWidgets import QToolBar, QWidgetAction
    barras = ventana.findChildren(QToolBar)
    assert len(barras) == 2
    for barra in barras:
        for a in barra.actions():
            if a.isSeparator() or isinstance(a, QWidgetAction):
                continue
            tip = a.toolTip()
            assert tip and not a.icon().isNull(), a.text()
            atajo = a.shortcut().toString()
            if atajo:
                assert atajo in tip, (a.text(), tip)
