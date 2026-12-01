"""Pruebas de humo de la pestaña Sismo (Qt real, sin mostrar en pantalla)."""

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
    w._mostrar_datos = lambda: None                                  # nunca abrir el diálogo modal de verdad
    w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    w.show()
    qapp.processEvents()
    yield w
    w._preguntar = lambda *a, **k: True
    w.close()
    w.deleteLater()
    qapp.sendPostedEvents(None, QEvent.Type.DeferredDelete)       # no acumular ventanas entre pruebas
    qapp.processEvents()


def _elegir(combo, dato):
    combo.setCurrentIndex(combo.findData(dato))
    combo.activated.emit(combo.currentIndex())


def _escribir(linea, texto):
    linea.setText(texto)
    linea.textEdited.emit(texto)


def _cambiar_norma(ventana, pais, norma=None):
    t = ventana.dialogo_proyecto
    t.combo_pais.setCurrentText(pais)
    t.combo_pais.activated.emit(t.combo_pais.currentIndex())
    if norma:
        t.combo_norma.setCurrentText(norma)
        t.combo_norma.activated.emit(t.combo_norma.currentIndex())


def test_nec_muestra_zona_y_suelo_y_elegir_cambia_kh(ventana):
    s = ventana.pestana_sismo
    assert set(s.entradas) == {"zona", "z_vi", "perfil"}
    assert s.etiqueta_kh.text() == f"k<sub>h</sub> = {0.6 * 0.5 * 1.12:.3f}"      # defectos: zona VI, Z = 0.50, perfil D
    _elegir(s.entradas["zona"], "IV")
    _elegir(s.entradas["perfil"], "C")
    assert ventana.documento.proyecto.sismo["datos"] == {"zona": "IV", "perfil": "C"}
    assert s.etiqueta_kh.text() == f"k<sub>h</sub> = {0.6 * 0.35 * 1.23:.3f}"
    assert s.tabla_pasos.rowCount() == 4
    assert not s.entradas["z_vi"].isEnabled()                      # z_vi solo cuenta en la zona VI
    assert "NEC" in s.tabla_pasos.item(0, 3).text()
    assert s.etiqueta_estatico.text() == "Estático: 1.50" and "1.05" in s.etiqueta_pseudo.text()
    assert "Tabla 5" in s.citas_minimos.text()


def test_valor_fuera_de_rango_muestra_error_y_no_cambia_el_proyecto(ventana):
    s = ventana.pestana_sismo
    antes = ventana.documento.proyecto.a_dict()
    _escribir(s.entradas["z_vi"], "1.5")
    assert ventana.documento.proyecto.a_dict() == antes
    assert not s.error_edicion.isHidden() and "fuera de rango" in s.error_edicion.text()
    assert s.entradas["z_vi"].text() == "1.5"                      # el texto tecleado no se borra
    _escribir(s.entradas["z_vi"], "0.6")
    assert s.error_edicion.isHidden()
    assert ventana.documento.proyecto.sismo["datos"]["z_vi"] == 0.6
    assert s.etiqueta_kh.text() == f"k<sub>h</sub> = {0.6 * 0.6 * 1.12:.3f}"


def test_texto_no_numerico_muestra_error_sin_excepcion(ventana):
    s = ventana.pestana_sismo
    antes = ventana.documento.proyecto.a_dict()
    _escribir(s.entradas["z_vi"], "abc")
    assert ventana.documento.proyecto.a_dict() == antes
    assert "no es un número" in s.error_edicion.text()
    _escribir(s.entradas["z_vi"], "0,55")                          # coma decimal
    assert ventana.documento.proyecto.sismo["datos"]["z_vi"] == 0.55


def test_ce020_y_personalizada_piden_kh_y_fs(ventana):
    _cambiar_norma(ventana, "Perú")
    s = ventana.pestana_sismo
    assert set(s.entradas) == {"kh"}
    assert not s.error_kh.isHidden() and "kh" in s.error_kh.text()      # sin kh no hay coeficiente: muestra el motivo
    assert s.tabla_pasos.isHidden()
    _escribir(s.entradas["kh"], "0.12")
    assert s.error_kh.isHidden() and s.etiqueta_kh.text() == "k<sub>h</sub> = 0.120"
    assert "art. 7.1.1" in s.citas_minimos.text()
    _cambiar_norma(ventana, "Otro")
    assert set(s.entradas) == {"kh", "fs_estatico", "fs_pseudo"}
    assert s.entradas["kh"].text() == ""                           # al cambiar la norma se vacían los datos
    assert not s.error_minimos.isHidden()
    _escribir(s.entradas["kh"], "0.1")
    _escribir(s.entradas["fs_estatico"], "1.4")
    _escribir(s.entradas["fs_pseudo"], "1.1")
    assert s.error_minimos.isHidden() and s.etiqueta_estatico.text() == "Estático: 1.40"
    assert s.etiqueta_kh.text() == "k<sub>h</sub> = 0.100"


def test_cambiar_de_norma_reconstruye_los_campos(ventana):
    s = ventana.pestana_sismo
    assert set(s.entradas) == {"zona", "z_vi", "perfil"}
    _cambiar_norma(ventana, "Colombia")
    assert set(s.entradas) == {"aa", "perfil", "grupo_uso", "material", "relacion"}
    assert s.etiqueta_kh.text().startswith("k<sub>h</sub> = ")
    assert s.tabla_pasos.rowCount() == 6
    assert "0.8" in s.notas_campo["relacion"].text()               # mínimo del material elegido (Tabla H.5.2-1)
    _elegir(s.entradas["material"], "roca")
    assert "1.0" in s.notas_campo["relacion"].text()
    ventana.documento.deshacer()
    assert s.entradas["material"].currentData() == "suelos"
    _cambiar_norma(ventana, "Ecuador", "NEC")
    assert set(s.entradas) == {"zona", "z_vi", "perfil"}


def test_condicion_temporal_reduce_kh(ventana):
    s = ventana.pestana_sismo
    kh_perm = s.etiqueta_kh.text()
    t = ventana.dialogo_proyecto
    t.combo_condicion.setCurrentText("Temporal")
    t.combo_condicion.activated.emit(t.combo_condicion.currentIndex())
    assert s.etiqueta_kh.text() != kh_perm
    assert s.tabla_pasos.rowCount() == 5
    assert s.etiqueta_estatico.text() == "Estático: 1.30"


def test_kv(ventana):
    s = ventana.pestana_sismo
    _escribir(s.campo_kv, "0,05")
    assert ventana.documento.proyecto.sismo["kv"] == 0.05
    _escribir(s.campo_kv, "0.9")
    assert ventana.documento.proyecto.sismo["kv"] == 0.05
    assert "entre 0 y 0.5" in s.error_edicion.text()
    _escribir(s.campo_kv, "")
    assert ventana.documento.proyecto.sismo["kv"] == 0.0 and s.error_edicion.isHidden()


def test_deshacer_actualiza_los_campos(ventana):
    s = ventana.pestana_sismo
    _elegir(s.entradas["zona"], "II")
    assert s.entradas["zona"].currentData() == "II"
    ventana.documento.deshacer()
    assert s.entradas["zona"].currentData() == "VI"


def test_tabla_de_pasos_con_dos_decimales_y_referencia(ventana):
    s = ventana.pestana_sismo
    assert s.tabla_pasos.horizontalHeaderItem(3).text() == "Referencia"
    assert s.tabla_pasos.item(0, 2).text() == "0.50"
    assert s.tabla_pasos.item(s.tabla_pasos.rowCount() - 1, 2).text() == "0.34"      # kh = 0.336 con 2 decimales
    assert s.etiqueta_kh.text() == "k<sub>h</sub> = 0.336"                             # el kh grande, con 3
    assert s.campo_kv.parent().findChildren(__import__("PySide6.QtWidgets", fromlist=["QLabel"]).QLabel)[0]         .text() == "k<sub>v</sub>"


def test_sismo_cambia_norma_y_condicion_y_el_dialogo_lo_refleja(ventana):
    s, d = ventana.pestana_sismo, ventana.dialogo_proyecto
    p = ventana.documento.proyecto
    assert [s.combo_norma.itemText(i) for i in range(s.combo_norma.count())] == ["NEC", "NSR-10", "CE.020",
                                                                                 "Personalizada"]
    _elegir_texto(s.combo_norma, "NSR-10")
    assert p.norma == "NSR-10" and p.pais == "Ecuador"                 # el país no cambia
    assert set(s.entradas) == {"aa", "perfil", "grupo_uso", "material", "relacion"}
    assert d.combo_norma.currentData() == "NSR-10"
    _elegir(s.combo_condicion, "temporal")
    assert p.condicion == "temporal" and d.combo_condicion.currentText() == "Temporal"
    d.combo_pais.setCurrentText("Perú")
    d.combo_pais.activated.emit(d.combo_pais.currentIndex())
    assert s.combo_norma.currentText() == "CE.020"
    ventana.documento.deshacer()
    assert s.combo_norma.currentText() == "NSR-10"


def _elegir_texto(combo, texto):
    combo.setCurrentText(texto)
    combo.activated.emit(combo.currentIndex())
