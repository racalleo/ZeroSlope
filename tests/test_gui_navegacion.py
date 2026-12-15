"""Barra de estado, coordenadas, menú del clic derecho y navegación del lienzo."""

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QEvent, Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402

from taludes.documento import Documento  # noqa: E402
from taludes.gui.app import App, crear_aplicacion  # noqa: E402
from taludes.gui.qtk import Evento  # noqa: E402
from taludes.proyecto import proyecto_ejemplo  # noqa: E402


@pytest.fixture(scope="session")
def qapp():
    return crear_aplicacion()


@pytest.fixture
def ventana(qapp):
    w = App(Documento(proyecto_ejemplo()))
    w._mostrar_datos = lambda: None
    w.abiertas = []
    w._mostrar_dialogo = w.abiertas.append
    w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    w.resize(1100, 680)
    w.show()
    qapp.processEvents()
    lz = w.lienzo_modelo
    w.menus = []
    lz._mostrar_menu = lambda entradas, ev: w.menus.append(entradas)      # nunca el menú modal
    yield w
    w._preguntar = lambda *a, **k: True
    w.close()
    w.deleteLater()
    qapp.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    qapp.processEvents()


def _en(lz, x, y, **kw):
    px, py = lz.vista.a_pantalla(x, y)
    return Evento(px, py, **kw)


def _textos(entradas):
    return [e[0] for e in entradas if e is not None]


def test_coordenadas_en_la_barra_de_estado(ventana):
    lz = ventana.lienzo_modelo
    lz._disparar("<Motion>", _en(lz, 12.0, 10.0))
    assert ventana.controles.etiqueta_coord.text() == "x = 12.00 m   y = 10.00 m"
    lz._disparar("<Leave>", Evento())
    assert ventana.controles.etiqueta_coord.text() == ""
    a = ventana.panel_analisis.lienzo
    ventana.poner_modo("analisis")
    a._disparar("<Motion>", _en(a, 5.0, 3.0))
    assert ventana.controles.etiqueta_coord.text() == "x = 5.00 m   y = 3.00 m"


def test_ajuste_y_paso_gobiernan_los_lienzos(ventana):
    c = ventana.controles
    c.campo_paso.setText("2")
    c.campo_paso.editingFinished.emit()
    assert ventana.lienzo_modelo.paso == 2.0 and ventana.panel_analisis.lienzo.paso == 2.0
    c.campo_paso.setText("-1")
    c.campo_paso.editingFinished.emit()
    assert c.campo_paso.text() == "2" and "paso" in ventana.statusBar().currentMessage().lower()


def test_barra_de_estado_ayuda_unidades_y_derechos(ventana):
    assert ventana.etiqueta_ayuda.completo.startswith("Clic: elegir")
    assert ventana.boton_unidades.text() == "tonf, m" and ventana.boton_unidades.parent() is ventana.statusBar()
    ventana.acciones["carga_puntual"].trigger()
    assert "carga puntual" in ventana.etiqueta_ayuda.completo
    ventana.poner_unidades("kN")
    assert ventana.boton_unidades.text() == "kN, m"
    ventana.acciones["opciones"].trigger()
    assert "grilla" in ventana.etiqueta_ayuda.completo


def test_menu_del_clic_derecho_segun_lo_que_hay_debajo(ventana):
    lz = ventana.lienzo_modelo

    def clic(x, y):
        lz._disparar("<Button-3>", _en(lz, x, y))
        return ventana.menus[-1]

    vertice = _textos(clic(12.0, 10.0))
    assert vertice[0] == "Borrar punto" and vertice[-1] == "Ajustar vista" and lz.sel_punto == 1
    linea = _textos(clic(6.0, 10.0))
    assert linea[0] == "Insertar vértice aquí" and "Borrar línea" not in linea
    contacto = _textos(clic(22.5, 2.0))
    assert "Borrar línea" in contacto and lz.sel_ref == ("contacto", 0)
    estrato = clic(30.0, -6.0)
    assert _textos(estrato)[0] == "Material del estrato 2" and lz.estrato_sel == 1
    assert [t for t, _f in estrato[0][1]] == ["Relleno", "Arcilla (actual)"]
    estrato[0][1][0][1]()                                     # asignar Relleno
    assert ventana.documento.proyecto.asignacion == [0, 0]
    dict((e[0], e[1]) for e in estrato if e)["Definir materiales..."]()
    assert ventana.abiertas == [ventana.dialogo_materiales]


def test_clic_derecho_y_escape_cancelan_la_herramienta(ventana):
    lz = ventana.lienzo_modelo
    ventana.acciones["contacto"].trigger()
    lz._disparar("<Button-1>", _en(lz, 0.0, 8.0))
    assert lz.trazado.puntos
    lz._disparar("<Button-3>", _en(lz, 5.0, 8.0))
    assert not lz.trazado.puntos and lz.herramienta == "contacto" and ventana.menus == []
    lz._disparar("<Button-3>", _en(lz, 5.0, 8.0))
    assert lz.herramienta == "seleccionar" and ventana.acciones["seleccionar"].isChecked()
    ventana.acciones["superficie"].trigger()
    QTest.keyClick(lz, Qt.Key.Key_Escape)
    assert lz.herramienta == "seleccionar"


def test_la_rueda_acerca_hacia_el_cursor(ventana):
    lz = ventana.lienzo_modelo
    px, py = lz.vista.a_pantalla(12.0, 10.0)
    escala = lz.vista.escala
    lz._disparar("<MouseWheel>", Evento(px, py, delta=120))
    assert lz.vista.escala > escala
    assert lz.vista.a_mundo(px, py) == pytest.approx((12.0, 10.0))


def test_boton_central_desplaza_y_doble_clic_ajusta(ventana):
    lz = ventana.lienzo_modelo
    antes = lz.vista.a_pantalla(0.0, 0.0)
    lz._disparar("<ButtonPress-2>", Evento(100, 100))
    lz._disparar("<B2-Motion>", Evento(150, 130))
    lz._disparar("<ButtonRelease-2>", Evento(150, 130))
    despues = lz.vista.a_pantalla(0.0, 0.0)
    assert (despues[0] - antes[0], despues[1] - antes[1]) == pytest.approx((50, 30))
    lz._disparar("<Double-Button-2>", Evento(10, 10))
    assert lz.vista.a_pantalla(0.0, 0.0) == pytest.approx(antes)


def test_zoom_y_ajustar_desde_las_acciones(ventana):
    lz = ventana.lienzo_modelo
    escala = lz.vista.escala
    ventana.acciones["zoom_mas"].trigger()
    assert lz.vista.escala == pytest.approx(escala * 1.25)
    ventana.acciones["zoom_menos"].trigger()
    assert lz.vista.escala == pytest.approx(escala)
    ventana.acciones["zoom_mas"].trigger()
    ventana.acciones["ajustar"].trigger()
    assert lz.vista.escala == pytest.approx(escala)


def test_borrar_sin_seleccion_avisa(ventana):
    ventana.acciones["borrar"].trigger()
    assert "Seleccione" in ventana.statusBar().currentMessage()
    ventana.lienzo_modelo.seleccionar(ref=("superficie",), punto=1)
    ventana.acciones["borrar"].trigger()
    assert len(ventana.documento.proyecto.superficie) == 3
