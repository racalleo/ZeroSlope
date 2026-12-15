"""Pruebas de humo del modo Análisis (Qt real, sin mostrar en pantalla; nunca QT_QPA_PLATFORM=offscreen)."""

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QEvent, QEventLoop, Qt, QTimer  # noqa: E402

from taludes.documento import Documento  # noqa: E402
from taludes.gui.app import App, crear_aplicacion  # noqa: E402
from taludes.gui.qtk import Evento  # noqa: E402
from taludes.proyecto import proyecto_ejemplo  # noqa: E402

GRILLA_CHICA = {"x_min": 5, "x_max": 25, "y_min": 14, "y_max": 24, "nx": 4, "ny": 4}
TANG_CHICA = {"y_min": -6, "y_max": 4, "pasos": 4}


@pytest.fixture(scope="session")
def qapp():
    return crear_aplicacion()


@pytest.fixture
def ventana(qapp):
    w = App(Documento(proyecto_ejemplo()))
    w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    w.show()
    qapp.processEvents()
    w.poner_modo("analisis")
    qapp.processEvents()
    yield w
    w._preguntar = lambda *a, **k: True
    w.close()
    w.deleteLater()
    qapp.sendPostedEvents(None, QEvent.Type.DeferredDelete)       # no acumular ventanas entre pruebas
    qapp.processEvents()


BLOQUEADAS = ("nuevo", "abrir", "datos", "materiales", "estratos", "sismo", "cargas", "def_modelo", "superficie",
              "borrar", "opciones", "proponer", "calcular", "ver_modelo", "ver_circulo", "dovelas", "memoria",
              "perfil", "deshacer", "rehacer")


def _bloqueado(ventana):
    """Durante el cálculo: menús, iconos, atajos (mismas acciones), explorador, modos y ventanas bloqueados."""
    assert [c for c in BLOQUEADAS if ventana.acciones[c].isEnabled()] == []
    assert ventana.acciones["cancelar"].isEnabled()
    assert not ventana.explorador.isEnabled() and not ventana.boton_unidades.isEnabled()
    assert not ventana.botones_modo["modelo"].isEnabled() and not ventana.botones_modo["resultados"].isEnabled()
    assert ventana.modo == "analisis" and not ventana.poner_modo("modelo")
    assert not any(w.isEnabled() for w in ventana.panel_resultados.ventanas())
    abiertas = []
    ventana._mostrar_dialogo = abiertas.append
    ventana._mostrar_datos = lambda: abiertas.append("datos")
    ventana.definir("materiales")                      # no abre nada mientras se calcula
    ventana.datos_proyecto()
    assert abiertas == []


def _escribir(campo, texto):
    campo.setText(texto)
    campo.editingFinished.emit()


def _esperar(qapp, condicion, limite_ms=60000):
    bucle = QEventLoop()
    reloj = QTimer()
    reloj.timeout.connect(lambda: bucle.quit() if condicion() else None)
    reloj.start(20)
    QTimer.singleShot(limite_ms, bucle.quit)
    bucle.exec()
    reloj.stop()
    assert condicion()


def _pixel(lienzo, x, y):
    return lienzo.vista.a_pantalla(x, y)


def _mouse(lienzo, evento, x, y):
    px, py = _pixel(lienzo, x, y)
    lienzo._disparar(evento, Evento(px, py))


def test_pestana_muestra_la_propuesta_automatica(ventana):
    a = ventana.panel_analisis
    assert ventana.documento.proyecto.analisis["grilla"] is None
    assert a.campos["g_nx"].text() == "15" and a.campos["t_pasos"].text() == "15"
    assert a.campos["g_x_min"].text() != ""
    assert "Propuesta" in a.nota_propuesta.text()
    assert not a.grupo_grilla.isHidden() and a.grupo_circulo.isHidden()


def test_editar_un_campo_cambia_el_proyecto_y_proponer_restaura(ventana):
    a = ventana.panel_analisis
    d = ventana.documento
    x_max_propuesto = a.campos["g_x_max"].text()
    _escribir(a.campos["g_nx"], "8")
    g = d.proyecto.analisis["grilla"]
    assert g["nx"] == 8 and g["x_max"] == pytest.approx(float(x_max_propuesto), abs=1e-3)
    assert "definidos" in a.nota_propuesta.text()
    _escribir(a.campos["t_pasos"], "5")
    assert d.proyecto.analisis["tangencias"]["pasos"] == 5
    a.proponer()
    assert d.proyecto.analisis["grilla"] is None and d.proyecto.analisis["tangencias"] is None
    assert a.campos["g_nx"].text() == "15" and "Propuesta" in a.nota_propuesta.text()


def test_valor_invalido_vuelve_al_valor_y_avisa(ventana):
    a = ventana.panel_analisis
    antes = ventana.documento.proyecto.a_dict()
    _escribir(a.campos["g_nx"], "abc")
    assert ventana.documento.proyecto.a_dict() == antes and a.campos["g_nx"].text() == "15"
    assert "no es un número" in ventana.statusBar().currentMessage()
    _escribir(a.campos["g_nx"], "2.5")
    assert ventana.documento.proyecto.a_dict() == antes and "entero" in ventana.statusBar().currentMessage()
    _escribir(a.campos["g_x_min"], "999")                     # x_min > x_max: lo rechaza el motor
    assert ventana.documento.proyecto.a_dict() == antes
    _escribir(a.campos["n_dovelas"], "3")
    assert ventana.documento.proyecto.analisis["n_dovelas"] == 30


def test_opciones(ventana):
    a, d = ventana.panel_analisis, ventana.documento
    _escribir(a.campos["n_dovelas"], "40")
    _escribir(a.campos["profundidad_min"], "1,5")
    _escribir(a.campos["peso_min"], "2")
    a.combo_variante.setCurrentIndex(a.combo_variante.findData("hvorslev"))
    a.combo_variante.activated.emit(a.combo_variante.currentIndex())
    a.casilla_refinar.click()
    an = d.proyecto.analisis
    assert (an["n_dovelas"], an["profundidad_min"], an["peso_min"], an["variante"], an["refinar"]) == \
           (40, 1.5, 2.0, "hvorslev", False)
    d.deshacer()
    assert a.casilla_refinar.isChecked()


def test_modo_circulo_muestra_sus_campos_y_crea_un_circulo(ventana):
    a, d = ventana.panel_analisis, ventana.documento
    a.combo_modo.setCurrentIndex(a.combo_modo.findData("circulo"))
    a.combo_modo.activated.emit(a.combo_modo.currentIndex())
    assert d.proyecto.analisis["modo"] == "circulo" and d.proyecto.analisis["circulo"] is not None
    assert a.grupo_grilla.isHidden() and not a.grupo_circulo.isHidden()
    _escribir(a.campos["c_R"], "18")
    assert d.proyecto.analisis["circulo"]["R"] == 18.0
    _escribir(a.campos["c_R"], "-3")
    assert d.proyecto.analisis["circulo"]["R"] == 18.0


def test_arrastrar_el_rectangulo_en_el_dibujo_actualiza_los_campos(ventana, qapp):
    a, d = ventana.panel_analisis, ventana.documento
    d.editar("Grilla", lambda p: p.poner_analisis(grilla=GRILLA_CHICA, tangencias=TANG_CHICA))
    l = a.lienzo
    ventana.controles.casilla.setChecked(False)
    qapp.processEvents()
    # esquina superior derecha (25, 24) -> (30, 26)
    _mouse(l, "<Button-1>", 25, 24)
    _mouse(l, "<B1-Motion>", 30, 26)
    _mouse(l, "<ButtonRelease-1>", 30, 26)
    g = d.proyecto.analisis["grilla"]
    assert g["x_max"] == pytest.approx(30, abs=0.05) and g["y_max"] == pytest.approx(26, abs=0.05)
    assert g["x_min"] == 5 and g["y_min"] == 14
    assert a.campos["g_x_max"].text() == "30" or a.campos["g_x_max"].text().startswith("30")
    # mover el interior: (15, 19) -> (17, 20)
    _mouse(l, "<Button-1>", 15, 19)
    _mouse(l, "<B1-Motion>", 17, 20)
    _mouse(l, "<ButtonRelease-1>", 17, 20)
    g2 = d.proyecto.analisis["grilla"]
    assert g2["x_min"] == pytest.approx(7, abs=0.05) and g2["y_min"] == pytest.approx(15, abs=0.05)
    assert g2["x_max"] - g2["x_min"] == pytest.approx(g["x_max"] - g["x_min"], abs=1e-6)
    # un arrastre completo es un solo paso de deshacer
    d.deshacer()
    assert d.proyecto.analisis["grilla"]["x_min"] == 5


def test_arrastrar_el_circulo_en_el_dibujo(ventana, qapp):
    a, d = ventana.panel_analisis, ventana.documento
    d.editar("Círculo", lambda p: p.poner_analisis(modo="circulo", circulo={"xc": 20.0, "yc": 25.0, "R": 15.0}))
    l = a.lienzo
    ventana.controles.casilla.setChecked(False)
    qapp.processEvents()
    _mouse(l, "<Button-1>", 20, 25)
    _mouse(l, "<B1-Motion>", 22, 27)
    _mouse(l, "<ButtonRelease-1>", 22, 27)
    c = d.proyecto.analisis["circulo"]
    assert (c["xc"], c["yc"]) == (pytest.approx(22, abs=0.05), pytest.approx(27, abs=0.05)) and c["R"] == 15.0
    _mouse(l, "<Button-1>", c["xc"] + 15, c["yc"])               # asa del radio
    _mouse(l, "<B1-Motion>", c["xc"] + 20, c["yc"])
    _mouse(l, "<ButtonRelease-1>", c["xc"] + 20, c["yc"])
    assert d.proyecto.analisis["circulo"]["R"] == pytest.approx(20, abs=0.05)
    assert a.campos["c_R"].text().startswith("20")


def test_calcular_el_ejemplo_termina_y_guarda_el_resultado(ventana, qapp):
    a, d = ventana.panel_analisis, ventana.documento
    d.editar("Grilla", lambda p: p.poner_analisis(grilla=GRILLA_CHICA, tangencias=TANG_CHICA, refinar=False))
    saltos = []
    a.al_resultado = lambda: saltos.append(1)
    a.calcular()
    assert a.calculando and not a.boton_calcular.isEnabled() and a.boton_cancelar.isEnabled()
    assert not a.panel_datos.isEnabled()
    _bloqueado(ventana)
    _esperar(qapp, lambda: not a.calculando)
    assert d.resultado is not None and not d.resultado.cancelado
    assert d.resultado.estatico.critico_bishop.bishop.fs > 0
    assert saltos == [1]
    assert a.boton_calcular.isEnabled() and not a.boton_cancelar.isEnabled() and a.panel_datos.isEnabled()
    assert ventana.botones_modo["modelo"].isEnabled() and ventana.accion_datos.isEnabled() and a.barra.isHidden()
    assert ventana.modo == "analisis"                  # al_resultado sustituido: la ventana no salta sola
    d.editar("Mover", lambda p: p.agregar_carga_puntual(3.0, 5.0))
    assert d.resultado is None


def test_calcular_con_proyecto_invalido_muestra_el_mensaje_sin_hilo(ventana):
    a, d = ventana.panel_analisis, ventana.documento
    d.editar("Norma", lambda p: p.poner_norma("Personalizada"))          # sin kh ni FS mínimos
    a.calcular()
    assert not a.calculando and a._trabajo is None
    assert not a.estado.isHidden() and "kh" in a.estado.text()
    assert d.resultado is None and a.boton_calcular.isEnabled()


def test_cancelar_deja_la_interfaz_usable(ventana, qapp):
    a, d = ventana.panel_analisis, ventana.documento
    d.editar("Grilla", lambda p: p.poner_analisis(
        grilla={"x_min": 0, "x_max": 30, "y_min": 12, "y_max": 30, "nx": 25, "ny": 25},
        tangencias={"y_min": -8, "y_max": 6, "pasos": 15}))
    a.calcular()
    a.cancelar()
    _esperar(qapp, lambda: not a.calculando)
    assert d.resultado is None and "cancelado" in a.estado.text()
    assert a.boton_calcular.isEnabled() and a.panel_datos.isEnabled() and ventana.botones_modo["modelo"].isEnabled()


def test_cerrar_la_ventana_con_calculo_en_curso_lo_cancela(ventana, qapp):
    a, d = ventana.panel_analisis, ventana.documento
    d.editar("Grilla", lambda p: p.poner_analisis(
        grilla={"x_min": 0, "x_max": 30, "y_min": 12, "y_max": 30, "nx": 25, "ny": 25},
        tangencias={"y_min": -8, "y_max": 6, "pasos": 15}))
    a.calcular()
    hilo = a._trabajo
    ventana._preguntar = lambda *args, **kw: True
    ventana.close()
    assert not hilo.en_curso
    qapp.processEvents()


def test_no_se_deshace_mientras_se_calcula(ventana, qapp):
    a, d = ventana.panel_analisis, ventana.documento
    d.editar("Grilla", lambda p: p.poner_analisis(grilla=GRILLA_CHICA, tangencias=TANG_CHICA, refinar=False))
    a.calcular()
    assert not ventana.accion_deshacer.isEnabled()
    ventana.deshacer()
    assert d.proyecto.analisis["grilla"] is not None
    _esperar(qapp, lambda: not a.calculando)
    assert ventana.accion_deshacer.isEnabled()
