"""Fase 7, T6: ventana Memoria (Qt real, sin mostrar en pantalla; nunca QT_QPA_PLATFORM=offscreen)."""

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QEvent, QEventLoop, Qt, QTimer  # noqa: E402

from casos_memoria import proyecto_de, resultado_de  # noqa: E402
from taludes import memoria  # noqa: E402
from taludes.documento import Documento  # noqa: E402
from taludes.gui.app import App, crear_aplicacion  # noqa: E402


@pytest.fixture(scope="session")
def qapp():
    return crear_aplicacion()


@pytest.fixture
def ventana(qapp):
    w = App(Documento(proyecto_de()))
    w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    w.show()
    qapp.processEvents()
    w.dialogo_memoria.show()
    qapp.processEvents()
    yield w
    w.panel_memoria.esperar_fin()
    w._preguntar = lambda *a, **k: True
    w.close()
    w.deleteLater()
    qapp.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    qapp.processEvents()


def _esperar(condicion, limite_ms=120000):
    bucle = QEventLoop()
    reloj = QTimer()
    reloj.timeout.connect(lambda: bucle.quit() if condicion() else None)
    reloj.start(20)
    QTimer.singleShot(limite_ms, bucle.quit)
    bucle.exec()
    reloj.stop()
    assert condicion()


def test_el_menu_memoria_va_despues_de_resultados_y_abre_la_ventana(ventana):
    textos = [a.text().replace("&", "") for a in ventana.menuBar().actions()]
    assert textos.index("Memoria") == textos.index("Resultados") + 1
    abiertas = []
    ventana._mostrar_dialogo = lambda d: abiertas.append((d, d.panel.subpestanas.currentIndex()))
    ventana.acciones["memoria"].trigger()
    ventana.acciones["perfil"].trigger()
    assert abiertas == [(ventana.dialogo_memoria, 3), (ventana.dialogo_memoria, 0)]
    assert ventana.dialogo_memoria.boton_aceptar.text() == "Cerrar" and ventana.dialogo_memoria.boton_cancelar is None


def test_sin_resultado_el_boton_esta_deshabilitado(ventana):
    m = ventana.panel_memoria
    assert ventana.documento.resultado is None
    assert not m.boton_generar.isEnabled()
    assert "Calcule primero" in m.etiqueta_estado.text()
    avisos = []
    m._mostrar_aviso = lambda t, x, p=None: avisos.append(x)
    m.generar()
    assert avisos and "Calcule primero" in avisos[0] and "F5" in avisos[0]


def test_con_resultado_el_boton_se_habilita(ventana):
    ventana.documento.poner_resultado(resultado_de())
    assert ventana.panel_memoria.boton_generar.isEnabled()


def test_cambiar_un_extra_actualiza_proyecto_datos_y_no_invalida_el_resultado(ventana):
    d = ventana.documento
    d.poner_resultado(resultado_de())
    m = ventana.panel_memoria
    m.campos["revisor"].setText("Ing. Nuevo")
    m.campos["revisor"].textEdited.emit("Ing. Nuevo")
    assert d.proyecto.datos["revisor"] == "Ing. Nuevo"
    assert d.resultado is not None and m.boton_generar.isEnabled()
    d.deshacer()
    assert m.campos["revisor"].text() == "Ing. Revisor"


def test_las_opciones_salen_de_los_controles(ventana):
    m = ventana.panel_memoria
    m.combo_nivel.setCurrentIndex(m.combo_nivel.findData("resumido"))
    m.casilla_mapa.setChecked(False)
    o = m.opciones()
    assert o.nivel == "resumido" and not o.incluir_mapa and o.incluir_dovelas


@pytest.mark.skipif(memoria.buscar_tectonic() is None, reason="Tectonic no está instalado")
def test_generar_produce_el_pdf_y_pregunta_si_abrirlo(ventana, tmp_path):
    ventana.documento.poner_resultado(resultado_de())
    m = ventana.panel_memoria
    destino = tmp_path / "Memoria_x.pdf"
    preguntas, abiertos = [], []
    m._pedir_guardar = lambda padre, titulo, filtro, nombre: preguntas.append(nombre) or str(destino)
    m._preguntar = lambda t, x, p=None: True
    m._abrir = abiertos.append
    m.generar()
    assert preguntas == ["Memoria_Talud_de_ejemplo.pdf"]
    assert m.generando and not ventana.acciones["materiales"].isEnabled()    # edición bloqueada mientras compila
    ventana.dialogo_memoria.reject()
    assert ventana.dialogo_memoria.isVisible()                              # ni se puede cerrar la ventana
    _esperar(lambda: not m.generando)
    assert destino.exists() and destino.stat().st_size > 0 and abiertos == [str(destino)]
    assert ventana.acciones["materiales"].isEnabled() and m.boton_generar.isEnabled()
    assert "NO CUMPLE" in m.etiqueta_estado.text()


def test_error_de_compilacion_se_muestra_sin_trazas(ventana, tmp_path, monkeypatch):
    ventana.documento.poner_resultado(resultado_de())
    m = ventana.panel_memoria
    monkeypatch.setattr(memoria, "buscar_tectonic", lambda: None)
    errores = []
    m._pedir_guardar = lambda *a: str(tmp_path / "x.pdf")
    m._mostrar_error = lambda t, x, p=None: errores.append(x)
    m._preguntar = lambda *a, **k: errores.append("preguntó") or False
    m.generar()
    _esperar(lambda: not m.generando)
    assert len(errores) == 1 and "Tectonic" in errores[0] and "Traceback" not in errores[0]
    assert "No se pudo generar" in m.etiqueta_estado.text() and m.boton_generar.isEnabled()


def test_cancelar_el_dialogo_de_guardar_no_hace_nada(ventana):
    ventana.documento.poner_resultado(resultado_de())
    m = ventana.panel_memoria
    m._pedir_guardar = lambda *a: ""
    m.generar()
    assert not m.generando
