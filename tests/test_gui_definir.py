"""Ventanas de definición (menú Definir): Aceptar deja un paso de deshacer, Cancelar restaura todo y los datos
inválidos se avisan dentro de la ventana."""

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QEvent, Qt  # noqa: E402
from PySide6.QtGui import QKeyEvent  # noqa: E402
from PySide6.QtWidgets import QPushButton  # noqa: E402

from taludes.documento import Documento  # noqa: E402
from taludes.gui.app import App, crear_aplicacion  # noqa: E402
from taludes.proyecto import proyecto_ejemplo  # noqa: E402

VENTANAS = ("materiales", "estratos", "sismo", "cargas", "modelo")


@pytest.fixture(scope="session")
def qapp():
    return crear_aplicacion()


@pytest.fixture
def ventana(qapp):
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


def _abrir(ventana, nombre):
    """Abre la ventana por su acción, sin el bucle modal; devuelve el diálogo visible."""
    abiertas = []

    def mostrar(d):
        d.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
        d.show()
        abiertas.append(d)

    ventana._mostrar_dialogo = mostrar
    ventana.acciones["def_modelo" if nombre == "modelo" else nombre].trigger()
    assert abiertas == [getattr(ventana, f"dialogo_{nombre}")]
    return abiertas[0]


def _editar(ventana, nombre, d):
    """Dos cambios reales hechos con los controles de la ventana."""
    if nombre == "materiales":
        d._abrir_material = lambda m: (m.campo_nombre.setText("Grava"), m.boton_aceptar.click())
        d.botones["agregar"].click()
        d._abrir_material = lambda m: (m.campos["c"].setText("3"), m.boton_aceptar.click())
        d.seleccionar(0)
        d.botones["modificar"].click()
    elif nombre == "estratos":
        for k, i in ((0, 1), (1, 0)):
            d.combos_estrato[k].setCurrentIndex(i)
            d.combos_estrato[k].activated.emit(i)
    elif nombre == "sismo":
        combo = d.panel.combo_norma
        combo.setCurrentIndex(combo.findText("Personalizada"))
        combo.activated.emit(combo.currentIndex())
        cond = d.panel.combo_condicion
        cond.setCurrentIndex(1)
        cond.activated.emit(1)
    elif nombre == "cargas":
        d.agregar_carga("puntual")
        d.agregar_carga("distribuida")
    else:
        for campo, texto in ((d.campo_y_fondo, "-14"), (d.campo_gamma_w, "1.01")):
            campo.setText(texto)
            campo.editingFinished.emit()


@pytest.mark.parametrize("nombre", VENTANAS)
def test_aceptar_deja_un_solo_paso_de_deshacer(ventana, nombre):
    doc = ventana.documento
    antes = doc.proyecto.a_dict()
    d = _abrir(ventana, nombre)
    assert doc.en_grupo and d.windowTitle()
    _editar(ventana, nombre, d)
    assert doc.proyecto.a_dict() != antes                    # los cambios se ven en vivo
    d.boton_aceptar.click()
    assert not d.isVisible() and not doc.en_grupo
    assert doc.puede_deshacer
    doc.deshacer()
    assert doc.proyecto.a_dict() == antes and not doc.puede_deshacer


@pytest.mark.parametrize("nombre", VENTANAS)
def test_cancelar_restaura_todo(ventana, nombre):
    doc = ventana.documento
    antes = doc.proyecto.a_dict()
    d = _abrir(ventana, nombre)
    _editar(ventana, nombre, d)
    d.boton_cancelar.click()
    assert doc.proyecto.a_dict() == antes
    assert not doc.puede_deshacer and not doc.puede_rehacer and not doc.modificado and not doc.en_grupo


@pytest.mark.parametrize("nombre", VENTANAS)
def test_sin_cambios_no_queda_paso_de_deshacer(ventana, nombre):
    d = _abrir(ventana, nombre)
    d.boton_aceptar.click()
    assert not ventana.documento.puede_deshacer and not ventana.documento.modificado


def test_escape_cancela_y_enter_no_cierra(ventana, qapp):
    doc = ventana.documento
    antes = doc.proyecto.a_dict()
    d = _abrir(ventana, "modelo")
    d.campo_y_fondo.setFocus()
    d.campo_y_fondo.setText("-20")
    qapp.sendEvent(d.campo_y_fondo, QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Return, Qt.KeyboardModifier.NoModifier))
    assert d.isVisible() and doc.proyecto.y_fondo == -20.0
    qapp.sendEvent(d, QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Escape, Qt.KeyboardModifier.NoModifier))
    assert not d.isVisible() and doc.proyecto.a_dict() == antes


def test_botones_abajo_a_la_derecha_y_tamano_recordado(ventana):
    d = _abrir(ventana, "cargas")
    textos = [d.fila_botones.itemAt(i).widget().text() for i in range(1, d.fila_botones.count())]
    assert textos == ["Aceptar", "Cancelar"] and d.fila_botones.itemAt(0).spacerItem() is not None
    d.resize(700, 500)
    d.boton_aceptar.click()
    d.resize(200, 200)
    from taludes.gui.dialogos import base
    assert (base._TAMANOS["DialogoCargas"].width(), base._TAMANOS["DialogoCargas"].height()) == (700, 500)


def test_el_resultado_vuelve_al_cancelar(ventana):
    from taludes import calculo
    doc = ventana.documento
    doc.editar("Grilla", lambda p: p.poner_analisis(grilla={"x_min": 14.0, "x_max": 26.0, "nx": 3, "y_min": 14.0,
                                                            "y_max": 26.0, "ny": 3},
                                                    tangencias={"y_min": -4.0, "y_max": 1.0, "pasos": 3}, refinar=False))
    doc.poner_resultado(calculo.ejecutar(doc.proyecto))
    r = doc.resultado
    d = _abrir(ventana, "modelo")
    d.campo_gamma_w.setText("1.05")
    d.campo_gamma_w.editingFinished.emit()
    assert doc.resultado is None and doc.resultado_desactualizado
    d.boton_cancelar.click()
    assert doc.resultado is r and not doc.resultado_desactualizado


def test_datos_del_proyecto_usa_la_misma_base(ventana):
    d = ventana.dialogo_proyecto
    d.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    antes = ventana.documento.proyecto.a_dict()
    d.show()
    assert ventana.documento.en_grupo and d.boton_cancelar is not None
    ventana.documento.editar("Dato", lambda p: p.poner_dato("cliente", "Otro"))
    d.boton_cancelar.click()
    assert ventana.documento.proyecto.a_dict() == antes and not ventana.documento.puede_deshacer


def test_las_ventanas_no_tienen_boton_predeterminado(ventana):
    d = _abrir(ventana, "materiales")
    assert [b.text() for b in d.findChildren(QPushButton) if b.autoDefault()] == []
    d.reject()


def test_un_dato_invalido_se_ve_en_la_ventana(ventana):
    d = _abrir(ventana, "sismo")
    d.panel.campo_kv.setText("abc")
    d.panel.campo_kv.textEdited.emit("abc")
    assert not d.panel.error_edicion.isHidden() and "número" in d.panel.error_edicion.text()
    assert ventana.documento.proyecto.sismo["kv"] == 0.0
    d.boton_aceptar.click()
    assert not ventana.documento.puede_deshacer
