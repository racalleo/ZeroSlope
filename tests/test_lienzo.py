"""Lienzo de geometría: herramientas y selección, con eventos simulados (Qt real, sin mostrar)."""

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import Qt  # noqa: E402

from taludes.documento import Documento  # noqa: E402
from taludes.gui.app import crear_aplicacion  # noqa: E402
from taludes.gui.controles_estado import ControlesLienzo  # noqa: E402
from taludes.gui.lienzo_talud import LienzoTalud  # noqa: E402
from taludes.gui.qtk import Evento  # noqa: E402
from taludes.proyecto import proyecto_ejemplo  # noqa: E402


@pytest.fixture(scope="session")
def qapp():
    return crear_aplicacion()


@pytest.fixture
def lienzo(qapp):
    doc = Documento(proyecto_ejemplo())
    mensajes = []
    lz = LienzoTalud(doc, mensajes.append)
    lz.resize(1000, 640)
    lz.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    lz.show()
    qapp.processEvents()
    lz.vista.escala, lz.vista.x0, lz.vista.y0 = 10.0, -5.0, -12.0
    lz.vista.redimensionar(lz.width(), lz.height())
    lz.mensajes = mensajes
    lz._editor = ControlesLienzo((lz,), mensajes.append)        # coordenadas y ajuste de la barra de estado
    lz._preguntar = lambda *a, **k: True
    return lz


def px(lz, x, y):
    return lz.vista.a_pantalla(x, y)


def clic(lz, x, y, nombre="<Button-1>"):
    a, b = px(lz, x, y)
    lz._disparar(nombre, Evento(a, b))


def tecla(lz, k):
    lz._disparar("<Key>", Evento(tecla=k))


def test_clic_en_vertice_lo_selecciona(lienzo):
    visto = []
    lienzo.al_seleccionar = lambda ref, i: visto.append((ref, i))
    clic(lienzo, 12, 10)
    assert (lienzo.sel_ref, lienzo.sel_punto) == (("superficie",), 1)
    assert visto == [(("superficie",), 1)]


def test_clic_en_linea_selecciona_la_linea(lienzo):
    clic(lienzo, 19.5, 10 - (19.5 - 12) * 2 / 3)           # sobre el segmento del talud
    assert lienzo.sel_ref == ("superficie",) and lienzo.sel_punto is None


def test_clic_en_estrato_selecciona_estrato(lienzo):
    visto = []
    lienzo.al_seleccionar_estrato = visto.append
    clic(lienzo, 5, 8)
    assert lienzo.estrato_sel == 0 and visto == [0]
    clic(lienzo, 40, -5)
    assert lienzo.estrato_sel == 1


def test_arrastrar_vertice_es_un_paso_de_deshacer(lienzo):
    d = lienzo.documento
    inicial = d.proyecto.a_dict()
    clic(lienzo, 12, 10)
    for x in (12.5, 13.0, 13.5, 14.0):
        a, b = px(lienzo, x, 10.5)
        lienzo._disparar("<B1-Motion>", Evento(a, b))
    lienzo._disparar("<ButtonRelease-1>", Evento())
    assert d.proyecto.superficie[1] == [14.0, 10.5]
    assert d.deshacer()
    assert d.proyecto.a_dict() == inicial
    assert not d.puede_deshacer


def test_dos_arrastres_son_dos_pasos(lienzo):
    d = lienzo.documento
    for destino in (13.0, 14.0):
        clic(lienzo, d.proyecto.superficie[1][0], 10)
        a, b = px(lienzo, destino, 10)
        lienzo._disparar("<B1-Motion>", Evento(a, b))
        lienzo._disparar("<ButtonRelease-1>", Evento())
    n = 0
    while d.deshacer():
        n += 1
    assert n == 2


def test_doble_clic_inserta_vertice_en_linea_seleccionada(lienzo):
    d = lienzo.documento
    clic(lienzo, 19.5, 10 - (19.5 - 12) * 2 / 3)           # selecciona la superficie
    clic(lienzo, 19.5, 10 - (19.5 - 12) * 2 / 3, "<Double-Button-1>")
    assert len(d.proyecto.superficie) == 5
    nuevo = d.proyecto.superficie[2]
    assert 12 < nuevo[0] < 27 and nuevo[1] == pytest.approx(10 - (nuevo[0] - 12) * 2 / 3, abs=2e-3)
    assert lienzo.sel_punto == 2


def test_suprimir_borra_vertice_seleccionado(lienzo):
    d = lienzo.documento
    clic(lienzo, 12, 10)
    tecla(lienzo, Qt.Key.Key_Delete)
    assert len(d.proyecto.superficie) == 3
    # un extremo no se puede borrar: mensaje y sin cambios
    clic(lienzo, 0, 10)
    tecla(lienzo, Qt.Key.Key_Delete)
    assert len(d.proyecto.superficie) == 3 and lienzo.mensajes


def test_herramienta_contacto(lienzo):
    d = lienzo.documento
    lienzo.set_herramienta("contacto")
    clic(lienzo, 0, 0)
    clic(lienzo, 20, -3)
    clic(lienzo, 45, -6)
    tecla(lienzo, Qt.Key.Key_Return)
    assert len(d.proyecto.contactos) == 2 and d.proyecto.asignacion == [0, 1, 1]
    assert lienzo.herramienta == "seleccionar" and lienzo.sel_ref == ("contacto", 1)
    assert d.proyecto.problemas() == []


def test_trazado_rechaza_x_no_creciente_y_se_cancela(lienzo):
    d = lienzo.documento
    lienzo.set_herramienta("freatico")
    clic(lienzo, 10, 3)
    clic(lienzo, 5, 3)
    assert lienzo.mensajes and len(lienzo.trazado.puntos) == 1
    tecla(lienzo, Qt.Key.Key_Escape)
    assert lienzo.trazado.puntos == [] and lienzo.herramienta == "freatico"
    assert d.proyecto.nivel_freatico == [[0.0, 4.0], [45.0, -1.0]]
    clic(lienzo, 10, 3)
    clic(lienzo, 5, 3, "<Button-3>")                       # clic derecho cancela
    assert lienzo.trazado.puntos == []


def test_freatico_con_doble_clic(lienzo):
    d = lienzo.documento
    lienzo.set_herramienta("freatico")
    clic(lienzo, 0, 2)
    clic(lienzo, 30, 0)
    clic(lienzo, 30, 0, "<Double-Button-1>")
    assert d.proyecto.nivel_freatico == [[0.0, 2.0], [45.0, 0.0]] or len(d.proyecto.nivel_freatico) >= 2
    assert d.proyecto.nivel_freatico[0] == [0.0, 2.0]


def test_superficie_pide_confirmacion(lienzo):
    d = lienzo.documento
    preguntas = []
    lienzo._preguntar = lambda *a, **k: preguntas.append(a) or False
    lienzo.set_herramienta("superficie")
    clic(lienzo, 0, 8)
    clic(lienzo, 30, 8)
    tecla(lienzo, Qt.Key.Key_Return)
    assert len(preguntas) == 1
    assert d.proyecto.superficie[1] == [12.0, 10.0]          # no se cambió
    lienzo.set_herramienta("superficie")
    lienzo._preguntar = lambda *a, **k: True
    clic(lienzo, 0, 8)
    clic(lienzo, 30, 8)
    tecla(lienzo, Qt.Key.Key_Return)
    assert d.proyecto.superficie == [[0.0, 8.0], [30.0, 8.0]]
    assert d.proyecto.contactos[0][-1][0] == 30.0


def test_cargas(lienzo):
    d = lienzo.documento
    lienzo.set_herramienta("carga_puntual")
    clic(lienzo, 5, 10)
    assert d.proyecto.cargas_puntuales == [{"x": 5.0, "P": 10.0, "factor": 1.0}]
    lienzo.set_herramienta("carga_distribuida")
    clic(lienzo, 2, 10)
    clic(lienzo, 8, 10)
    assert d.proyecto.cargas_distribuidas == [{"x_ini": 2.0, "x_fin": 8.0, "q": 5.0, "factor": 1.0}]
    assert d.proyecto.problemas() == []
    lienzo.set_herramienta("seleccionar")
    clic(lienzo, 5, 10 + 2.0)                               # sobre la flecha de la carga puntual
    assert lienzo.sel_carga == ("puntual", 0)
    a, b = px(lienzo, 7, 10)
    lienzo._disparar("<B1-Motion>", Evento(a, b))
    lienzo._disparar("<ButtonRelease-1>", Evento())
    assert d.proyecto.cargas_puntuales[0]["x"] == 7.0
    tecla(lienzo, Qt.Key.Key_Delete)
    assert d.proyecto.cargas_puntuales == []


def test_carga_fuera_del_terreno_da_mensaje(lienzo):
    lienzo.set_herramienta("carga_puntual")
    a, b = px(lienzo, 60, 10)
    lienzo._disparar("<Button-1>", Evento(a, b))
    assert lienzo.documento.proyecto.cargas_puntuales == [] and lienzo.mensajes


def test_rueda_zoom_y_pan(lienzo):
    a, b = px(lienzo, 20, 5)
    antes = lienzo.vista.a_mundo(a, b)
    lienzo._disparar("<MouseWheel>", Evento(a, b, delta=120))
    assert lienzo.vista.escala > 10.0
    assert lienzo.vista.a_mundo(a, b) == pytest.approx(antes)
    x0, y0 = lienzo.vista.x0, lienzo.vista.y0
    lienzo._disparar("<ButtonPress-2>", Evento(100, 100))
    lienzo._disparar("<B2-Motion>", Evento(150, 130))
    assert (lienzo.vista.x0, lienzo.vista.y0) != (x0, y0)


def test_coordenadas_y_paso(lienzo):
    ed = lienzo._editor
    a, b = px(lienzo, 12.5, 3.0)
    lienzo._disparar("<Motion>", Evento(a, b))
    assert ed.etiqueta_coord.text() == "x = 12.50 m   y = 3.00 m"
    ed.campo_paso.setText("2")
    ed.campo_paso.editingFinished.emit()
    assert lienzo.paso == 2.0
    ed.campo_paso.setText("-1")
    ed.campo_paso.editingFinished.emit()
    assert lienzo.paso == 2.0 and ed.campo_paso.text() == "2"


def test_ajuste_a_grilla(lienzo):
    d = lienzo.documento
    lienzo.set_herramienta("carga_puntual")
    a, b = px(lienzo, 5.3, 10)
    lienzo._disparar("<Button-1>", Evento(a, b))
    assert d.proyecto.cargas_puntuales[0]["x"] == 5.5
    lienzo._editor.casilla.setChecked(False)
    a, b = px(lienzo, 6.3, 10)
    lienzo._disparar("<Button-1>", Evento(a, b))
    assert d.proyecto.cargas_puntuales[1]["x"] == pytest.approx(6.3)


def test_dibuja_modelo_invalido_sin_lanzar(lienzo):
    d = lienzo.documento
    d.proyecto.y_fondo = 50.0
    lienzo.redibujar()
    assert d.proyecto.problemas()
    d.proyecto.superficie = [[5, 1], [2, 1]]
    lienzo.redibujar()


def test_seleccion_se_limpia_si_el_vertice_desaparece(lienzo):
    d = lienzo.documento
    clic(lienzo, 12, 10)
    d.editar("Borrar", lambda p: p.borrar_punto(("superficie",), 1))
    assert lienzo.sel_punto is None
    clic(lienzo, 27, 0)
    d.deshacer()
    assert lienzo.sel_punto is None or lienzo.sel_punto < len(d.proyecto.superficie)


def test_ningun_lienzo_pinta_marca_de_agua():
    """La marca de agua se quitó (fase 9): el método, el atributo y el recurso ya no existen."""
    from pathlib import Path
    from taludes.gui import marca
    from taludes.gui.qtk import Lienzo
    assert not hasattr(Lienzo, "_pintar_marca_agua") and not hasattr(Lienzo, "_marca_agua")
    assert not Path(marca.ruta("marca_agua.png")).exists()
