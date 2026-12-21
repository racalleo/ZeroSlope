"""Pruebas de humo del modo Resultados (Qt real, sin mostrar en pantalla)."""

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QEvent, Qt  # noqa: E402
from PySide6.QtWidgets import QLabel  # noqa: E402

from taludes import calculo  # noqa: E402
from taludes.documento import Documento  # noqa: E402
from taludes.gui.app import App, crear_aplicacion  # noqa: E402
from taludes.gui.lienzo_resultados import color_escala  # noqa: E402
from taludes.proyecto import proyecto_ejemplo  # noqa: E402

GRILLA = {"x_min": 5, "x_max": 25, "y_min": 14, "y_max": 24, "nx": 4, "ny": 4}
TANG = {"y_min": -6, "y_max": 4, "pasos": 4}


def _proyecto(modo="busqueda"):
    p = proyecto_ejemplo()
    p.poner_sismo_dato("zona", "IV")
    p.poner_analisis(grilla=GRILLA, tangencias=TANG, refinar=False, metodos=["bishop", "fellenius"])
    if modo == "circulo":
        p.poner_analisis(modo="circulo", circulo={"xc": 15.0, "yc": 18.0, "R": 18.0})
    return p


@pytest.fixture(scope="module")
def resultado():
    return calculo.ejecutar(_proyecto())


@pytest.fixture(scope="module")
def resultado_circulo():
    return calculo.ejecutar(_proyecto("circulo"))


@pytest.fixture(scope="session")
def qapp():
    return crear_aplicacion()


@pytest.fixture
def ventana(qapp):
    w = App(Documento(_proyecto()))
    w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    w.show()
    qapp.processEvents()
    yield w
    w._preguntar = lambda *a, **k: True
    w.close()
    w.deleteLater()
    qapp.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    qapp.processEvents()


def _elegir(combo, dato):
    combo.setCurrentIndex(combo.findData(dato))
    combo.activated.emit(combo.currentIndex())


def test_sin_resultado_muestra_el_cartel(ventana):
    r = ventana.panel_resultados
    assert r.pila.currentWidget() is r.cartel
    assert "Aún no hay resultados" in r.cartel.text()


def test_resumen_tiene_cuatro_filas_con_estado_y_colores(ventana, resultado):
    ventana.documento.poner_resultado(resultado)
    r = ventana.panel_resultados
    assert r.pila.currentWidget() is r.contenido
    t = r.tabla_resumen
    assert t.rowCount() == 4
    assert [t.item(i, 0).text() for i in range(4)] == ["Estática", "Estática", "Pseudo-estática", "Pseudo-estática"]
    assert [t.item(i, 1).text() for i in range(4)] == ["Bishop simplificado", "Fellenius"] * 2
    estados = [t.item(i, 5).text() for i in range(4)]
    assert all(e in ("Cumple", "No cumple", "Inestable", "Sin resultado") for e in estados)
    from taludes.gui.qtk import COLOR_FILA
    fg, bg = COLOR_FILA["cumple"] if estados[0] == "Cumple" else COLOR_FILA["nocumple"]
    assert t.item(0, 5).background().color().name() == bg
    assert "centro (" in t.item(0, 7).text() and "R = " in t.item(0, 7).text()
    assert t.item(2, 3).text() == "1.05" and t.item(0, 3).text() == "1.50"
    assert t.item(0, 6).text() == "0.000" and t.item(2, 6).text() != "0.000"
    assert t.item(0, 2).text() == f"{resultado.estatico.verificacion_bishop.fs:.3f}"


def test_aviso_de_borde_de_la_grilla_es_claro(ventana, resultado):
    ventana.documento.poner_resultado(resultado)
    r = ventana.panel_resultados
    hay_borde = any("borde de la grilla" in a for a in resultado.avisos)
    assert hay_borde, "la grilla chica de la prueba debe dejar el crítico en el borde"
    textos = [r.zona_avisos.itemAt(k).widget().findChildren(QLabel)[-1].text() for k in range(r.zona_avisos.count())]
    assert any("borde de la grilla" in t for t in textos)
    assert not r.nota_borde.isHidden() and "ampliar la grilla" in r.nota_borde.text()
    assert not any("conviene ampliar" in t for t in textos)           # la sugerencia se dice una sola vez


def test_cambiar_condicion_y_metodo_actualiza_dibujo_y_dovelas(ventana, resultado):
    ventana.documento.poner_resultado(resultado)
    r = ventana.panel_resultados
    n_est = len(resultado.estatico.critico_bishop.discretizacion.dovelas)
    assert r.tabla_dovelas.rowCount() == n_est
    assert r.tabla_totales.rowCount() == 1 and r.tabla_totales.item(0, 0).text() == "Σ"
    assert r.tabla_dovelas.columnCount() == 13
    leyenda0 = r.lienzo_circulo.leyenda_texto
    assert "Bishop" in leyenda0 and "Estática" in leyenda0
    _elegir(r.combo_condicion, "pseudoestatico")
    n_ps = len(resultado.pseudoestatico.critico_bishop.discretizacion.dovelas)
    assert r.tabla_dovelas.rowCount() == n_ps
    assert "Pseudo-estática" in r.lienzo_circulo.leyenda_texto != leyenda0
    assert r.lienzo_circulo.analisis is resultado.pseudoestatico.critico_bishop
    _elegir(r.combo_metodo, "fellenius")
    assert r.lienzo_circulo.analisis is resultado.pseudoestatico.critico_fellenius
    assert r.tabla_dovelas.item(0, 12).text() == "-"                   # m_α solo existe en Bishop
    assert "Fellenius" in r.lienzo_circulo.leyenda_texto
    assert r.lienzo_mapa.metodo == "fellenius" and "Pseudo-estática" in r.lienzo_mapa.titulo


def test_tabla_de_dovelas_coincide_con_el_motor(ventana, resultado):
    ventana.documento.poner_resultado(resultado)
    r = ventana.panel_resultados
    crit = resultado.estatico.critico_bishop
    dv, fila = crit.discretizacion.dovelas[0], crit.bishop.filas[0]
    t = r.tabla_dovelas
    assert t.item(0, 1).text() == f"{dv.b:.3f}" and t.item(0, 2).text() == f"{dv.alfa:.2f}"
    assert t.item(0, 9).text() == f"{fila.actuante:.3f}" and t.item(0, 12).text() == f"{fila.m_alfa:.3f}"
    n = len(crit.discretizacion.dovelas)
    assert r.tabla_totales.item(0, 11).text() == f"{sum(f.resistente for f in crit.bishop.filas):.3f}"
    assert "e+" not in "".join(t.item(i, j).text() for i in range(t.rowCount()) for j in range(t.columnCount()))


def test_invalidar_el_documento_muestra_el_cartel(ventana, resultado):
    ventana.documento.poner_resultado(resultado)
    ventana.documento.editar("Carga", lambda p: p.agregar_carga_puntual(3.0, 5.0))
    r = ventana.panel_resultados
    assert r.pila.currentWidget() is r.cartel
    assert "desactualizados" in r.cartel.text() and "calcule de nuevo" in r.cartel.text()
    ventana.documento.poner_resultado(resultado)
    assert r.pila.currentWidget() is r.contenido
    ventana.documento.nuevo()
    assert "Aún no hay resultados" in r.cartel.text()


def test_modo_circulo_oculta_el_mapa(ventana, resultado, resultado_circulo):
    r = ventana.panel_resultados
    ventana.documento.poner_resultado(resultado)
    assert not r.botones_vista["mapa"].isHidden()
    ventana.documento.poner_resultado(resultado_circulo)
    assert r.botones_vista["mapa"].isHidden() and not ventana.acciones["ver_mapa"].isEnabled()
    assert r.tabla_resumen.rowCount() == 4 and r.lienzo_circulo.analisis is not None
    assert "Círculo definido" in r.etiqueta_datos.text()


def test_mapa_colorea_los_centros_y_marca_el_minimo(ventana, resultado):
    ventana.documento.poner_resultado(resultado)
    r = ventana.panel_resultados
    ventana.ver_resultados("mapa")
    assert ventana.modo == "resultados" and ventana.lienzo_actual() is r.lienzo_mapa
    m = r.lienzo_mapa
    m.redibujar()
    assert len(m.mapa) == 16
    lo, hi = m.rango()
    assert lo < hi
    assert any(it["tipo"] == "texto" and "FS mínimo" in it["text"] for it in m._items)
    assert color_escala(0) == "#c0392b" and color_escala(1) == "#279650"


def test_guardar_imagen_del_circulo(ventana, resultado, tmp_path, qapp):
    ventana.documento.poner_resultado(resultado)
    r = ventana.panel_resultados
    ruta = str(tmp_path / "c.png")
    r._pedir_guardar = lambda *a, **k: ruta
    ventana.ver_resultados("circulo")
    r.boton_imagen.click()
    from pathlib import Path
    assert Path(ruta).stat().st_size > 1000
    ruta2 = str(tmp_path / "sin_extension")
    r._pedir_guardar = lambda *a, **k: ruta2
    ventana.ver_resultados("mapa")
    r.boton_imagen.click()
    assert Path(ruta2 + ".png").exists()


def test_calcular_y_saltar_a_resultados(ventana, qapp):
    from test_gui_analisis import _esperar
    a = ventana.panel_analisis
    ventana.acciones["calcular"].trigger()             # F5 desde el modo modelo
    assert ventana.modo == "analisis" and a.calculando
    _esperar(qapp, lambda: not a.calculando)
    assert ventana.modo == "resultados"
    assert ventana.documento.resultado is not None
    assert ventana.panel_resultados.tabla_resumen.rowCount() == 4


def test_modo_resultados_deshabilitado_sin_resultado_y_avisa_desactualizado(ventana, resultado):
    assert not ventana.botones_modo["resultados"].isEnabled() and not ventana.acciones["dovelas"].isEnabled()
    assert not ventana.poner_modo("resultados") and ventana.modo == "modelo"
    ventana.documento.poner_resultado(resultado)
    assert ventana.botones_modo["resultados"].isEnabled() and ventana.poner_modo("resultados")
    ventana.documento.editar("Carga", lambda p: p.agregar_carga_puntual(3.0, 5.0))
    r = ventana.panel_resultados
    assert ventana.modo == "resultados"                           # se queda y avisa
    assert r.vista.currentWidget() is r.cartel_vista and "desactualizados" in r.cartel_vista.text()
    assert ventana.botones_modo["resultados"].isEnabled() and not ventana.acciones["imagen"].isEnabled()
    assert "desactualizados" in ventana.explorador.elemento(("resultados",)).text(0)
    ventana.documento.nuevo()
    assert ventana.modo == "modelo" and not ventana.botones_modo["resultados"].isEnabled()


def test_ventanas_de_dovelas_y_resumen_no_modales(ventana, resultado, qapp):
    ventana.documento.poner_resultado(resultado)
    r = ventana.panel_resultados
    ventana.acciones["dovelas"].trigger()
    ventana.acciones["resumen"].trigger()
    qapp.processEvents()
    for w in r.ventanas():
        assert w.isVisible() and not w.isModal()
    assert ventana.modo == "resultados"
    ventana.documento.editar("Carga", lambda p: p.agregar_carga_puntual(3.0, 5.0))
    assert not any(w.isVisible() for w in r.ventanas())            # no quedan cifras que ya no valen


def test_los_rotulos_de_carga_no_tapan_los_puntos_del_mapa(ventana, resultado):
    from taludes.gui.etiquetas import choca
    from taludes.motor.busqueda import FsCentro
    ventana.documento.proyecto.agregar_carga_distribuida(0.0, 9.0, 5.0)
    ventana.documento.poner_resultado(resultado)
    ventana.ver_resultados("mapa")
    m = ventana.panel_resultados.lienzo_mapa
    puntos = tuple(FsCentro(x, y, {"bishop": 1.2 + 0.01 * x}) for x in (0.0, 3.0, 6.0, 9.0) for y in (11.5, 13.0))
    m.mostrar(puntos, "bishop", "Mapa de prueba")
    m.redibujar(forzar=True)
    assert m._rotulos_carga and all(r is not None for r in m._rotulos_carga.values())
    for r in m._rotulos_carga.values():
        for p in puntos:
            px, py = m._a_px(p.xc, p.yc)
            assert not choca(r, (px - 4, py - 4, px + 4, py + 4)), (r, px, py)


def test_el_recuadro_de_titulo_no_tapa_los_numeros_del_eje_y(ventana, resultado):
    ventana.documento.poner_resultado(resultado)
    ventana.ver_resultados("mapa")
    m = ventana.panel_resultados.lienzo_mapa
    m.redibujar(forzar=True)
    x0 = m.rect_leyenda("Mapa de FS")[0]
    rotulos = [m._caja_texto(it) for it in m._items if it["tipo"] == "texto" and it["anchor"] == "sw"]
    assert rotulos and all(x0 > r.right() for r in rotulos)
