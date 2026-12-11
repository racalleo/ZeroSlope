"""Fase 9, T5: pestaña Resultados rediseñada (tarjetas de veredicto, avisos con jerarquía, ampliar la grilla)."""

from dataclasses import replace

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QEvent, Qt  # noqa: E402
from PySide6.QtWidgets import QLabel  # noqa: E402

from casos_memoria import proyecto_de, resultado_de  # noqa: E402
from taludes.documento import Documento  # noqa: E402
from taludes.gui.app import App, crear_aplicacion  # noqa: E402
from taludes.motor.normas.base import verificar  # noqa: E402


@pytest.fixture(scope="session")
def qapp():
    return crear_aplicacion()


@pytest.fixture
def ventana(qapp):
    w = App(Documento(proyecto_de()))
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


def _con_fs(resultado, estatico, pseudo):
    """Copia del resultado con los FS de Bishop y Fellenius de cada condición (None = sin resultado)."""
    def cambiar(cond, fs):
        return replace(cond, verificacion_bishop=verificar(fs, cond.minimo),
                       verificacion_fellenius=verificar(fs, cond.minimo))
    return replace(resultado, estatico=cambiar(resultado.estatico, estatico),
                   pseudoestatico=cambiar(resultado.pseudoestatico, pseudo))


@pytest.mark.parametrize("fs,texto", [(2.5, "CUMPLE"), (1.2, "NO CUMPLE"), (0.8, "INESTABLE"), (None, "SIN RESULTADO")])
def test_tarjetas_muestran_el_estado_global_en_los_cuatro_casos(ventana, fs, texto):
    r = _con_fs(resultado_de(), fs, 2.5)
    ventana.documento.poner_resultado(r)
    t = ventana.pestana_resultados.tarjetas
    assert t["estatico"].etiqueta_estado.text() == texto
    assert t["pseudoestatico"].etiqueta_estado.text() == "CUMPLE"
    caja = {"CUMPLE": "cumple", "NO CUMPLE": "nocumple", "INESTABLE": "nocumple", "SIN RESULTADO": "info"}[texto]
    assert t["estatico"].etiqueta_estado.property("caja") == caja


def test_tarjeta_trae_fs_minimo_margen_y_kh(ventana):
    r = resultado_de()
    ventana.documento.poner_resultado(r)
    t = ventana.pestana_resultados.tarjetas["pseudoestatico"]
    v = r.pseudoestatico.verificacion_bishop
    linea = t.lineas["bishop"].text()
    assert f"{v.fs:.3f}" in linea and f"{v.minimo:.2f}" in linea and f"{v.margen * 100:+.1f} %" in linea
    assert "Fellenius" in t.lineas["fellenius"].text()
    assert f"{r.pseudoestatico.kh:.3f}" in t.etiqueta_kh.text()


def test_veredicto_general_como_la_memoria(ventana):
    ventana.documento.poner_resultado(_con_fs(resultado_de(), 2.5, 2.5))
    e = ventana.pestana_resultados.etiqueta_veredicto
    assert e.text() == "Veredicto: CUMPLE" and e.property("caja") == "cumple"
    ventana.documento.poner_resultado(_con_fs(resultado_de(), 1.2, 0.9))
    assert e.text() == "Veredicto: NO CUMPLE: 4 observaciones" and e.property("caja") == "nocumple"
    assert "Estática" in e.toolTip()


def test_el_resumen_tiene_dibujo_del_circulo_a_la_derecha(ventana):
    ventana.documento.poner_resultado(resultado_de())
    r = ventana.pestana_resultados
    assert r.lienzo_resumen.analisis is r.lienzo_circulo.analisis
    assert r.lienzo_resumen.analisis is resultado_de().estatico.critico_bishop


def test_avisos_con_jerarquia_info_gris_y_atencion_ambar_sin_rojo(ventana):
    ventana.documento.poner_resultado(resultado_de())
    r = ventana.pestana_resultados
    cajas = []
    for k in range(r.zona_avisos.count()):
        fila = r.zona_avisos.itemAt(k).widget()
        etiquetas = fila.findChildren(QLabel)
        cajas.append((etiquetas[-1].property("caja"), any(e.property("insignia") for e in etiquetas)))
    assert ("aviso", False) in cajas                      # el borde de la grilla: ámbar
    assert ("info", True) in cajas                        # agua sobre el terreno: gris con la "i"
    assert not any(c == "nocumple" for c, _ in cajas)     # el rojo es solo para no cumple e inestable


def test_boton_ampliar_amplia_el_lado_alcanzado_y_calcula(ventana):
    ventana.documento.poner_resultado(resultado_de())
    r = ventana.pestana_resultados
    assert not r.boton_ampliar.isHidden()
    g0 = dict(ventana.documento.proyecto.analisis["grilla"])
    llamadas = []
    r.al_ampliar = lambda: llamadas.append(1)
    r.boton_ampliar.click()
    g1 = ventana.documento.proyecto.analisis["grilla"]
    assert g1["x_max"] == pytest.approx(g0["x_max"] + 0.3 * (g0["x_max"] - g0["x_min"]))     # lado derecho
    assert g1["x_min"] == g0["x_min"] and llamadas == [1]
    assert ventana.documento.resultado is None            # el cambio invalida el resultado


def test_boton_ampliar_de_la_ventana_pasa_a_analisis_y_calcula(ventana, qapp):
    from test_gui_analisis import _esperar
    ventana.documento.poner_resultado(resultado_de())
    ventana.pestanas.setCurrentWidget(ventana.pestana_resultados)
    ventana.pestana_resultados.boton_ampliar.click()
    assert ventana.pestana_analisis.calculando
    assert ventana.pestanas.currentWidget() is ventana.pestana_analisis
    _esperar(qapp, lambda: not ventana.pestana_analisis.calculando)
    assert ventana.documento.resultado is not None
    assert ventana.pestanas.currentWidget() is ventana.pestana_resultados


def test_sin_borde_no_hay_boton_ni_nota(ventana):
    p = proyecto_de(modo="circulo")
    ventana.documento.nuevo()
    ventana.documento.editar("Cargar", lambda q: q.__dict__.update(p.copia().__dict__))
    ventana.documento.poner_resultado(resultado_de(modo="circulo"))
    r = ventana.pestana_resultados
    assert r.boton_ampliar.isHidden() and r.nota_borde.isHidden()


def test_totales_en_fila_fija_bajo_la_tabla(ventana):
    ventana.documento.poner_resultado(resultado_de())
    r = ventana.pestana_resultados
    crit = resultado_de().estatico.critico_bishop
    n = len(crit.discretizacion.dovelas)
    assert r.tabla_dovelas.rowCount() == n                # la tabla ya no lleva el total como última fila
    assert r.tabla_totales.rowCount() == 1
    assert r.tabla_totales.item(0, 0).text() == "Σ"
    assert r.tabla_totales.item(0, 4).text() == f"{sum(d.W for d in crit.discretizacion.dovelas):.3f}"
    assert r.tabla_totales.maximumHeight() <= 40 and not r.tabla_totales.horizontalHeader().isVisible()
