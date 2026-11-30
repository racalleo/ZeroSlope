"""Pruebas de humo de la interfaz (Qt real, sin mostrar en pantalla; nunca QT_QPA_PLATFORM=offscreen)."""

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import Qt  # noqa: E402

from taludes.documento import Documento  # noqa: E402
from taludes.gui.app import App, crear_aplicacion  # noqa: E402
from taludes.proyecto import proyecto_ejemplo  # noqa: E402

SUP = ("superficie",)


@pytest.fixture(scope="session")
def qapp():
    return crear_aplicacion()


@pytest.fixture
def ventana(qapp):
    w = App(Documento(proyecto_ejemplo()))
    w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    w.show()
    qapp.processEvents()
    yield w
    w._preguntar = lambda *a, **k: True
    w.close()
    qapp.processEvents()


def test_ventana_y_pestanas(ventana):
    nombres = [ventana.pestanas.tabText(i) for i in range(ventana.pestanas.count())]
    assert nombres == ["Proyecto", "Geometría", "Materiales"]
    assert ventana.windowTitle() == "ZeroSlope - Sin título"


def test_titulo_con_asterisco_y_guardar(ventana, tmp_path):
    d = ventana.documento
    d.editar("Agregar carga", lambda p: p.agregar_carga_puntual(3.0, 10.0))
    assert ventana.windowTitle() == "ZeroSlope - Sin título*"
    ruta = str(tmp_path / "t.talud")
    ventana._pedir_guardar = lambda *a, **k: ruta
    assert ventana.guardar() is True
    assert ventana.windowTitle() == "ZeroSlope - t.talud"


def test_guardar_agrega_extension(ventana, tmp_path):
    ventana._pedir_guardar = lambda *a, **k: str(tmp_path / "sin_ext")
    ventana.guardar_como()
    assert ventana.documento.ruta.endswith("sin_ext.talud")


def test_deshacer_habilita_y_deshabilita(ventana):
    assert not ventana.accion_deshacer.isEnabled()
    ventana.documento.editar("Agregar carga", lambda p: p.agregar_carga_puntual(3.0, 10.0))
    assert ventana.accion_deshacer.isEnabled()
    assert "Agregar carga" in ventana.accion_deshacer.text()
    ventana.accion_deshacer.trigger()
    assert not ventana.accion_deshacer.isEnabled()
    assert ventana.accion_rehacer.isEnabled()
    assert ventana.windowTitle().endswith("*")           # deshacer deja el documento marcado como modificado


def test_nuevo_pregunta_si_hay_cambios(ventana):
    ventana.documento.editar("A", lambda p: p.agregar_carga_puntual(3.0, 10.0))
    preguntas = []
    ventana._preguntar = lambda *a, **k: preguntas.append(a) or False
    ventana.nuevo()
    assert len(preguntas) == 1 and ventana.documento.proyecto.cargas_puntuales
    ventana._preguntar = lambda *a, **k: True
    ventana.nuevo()
    assert ventana.documento.proyecto.cargas_puntuales == []


def test_abrir_archivo_corrupto_no_rompe(ventana, tmp_path, monkeypatch):
    mal = tmp_path / "mal.talud"
    mal.write_text("esto no es json", encoding="utf-8")
    ventana._pedir_abrir = lambda *a, **k: str(mal)
    errores = []
    from taludes.gui import app as modulo
    monkeypatch.setattr(modulo.mensajes, "showerror", lambda *a, **k: errores.append(a))
    ventana.abrir()
    assert len(errores) == 1
