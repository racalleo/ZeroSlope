"""Documentos de ayuda: lista sin Qt y menú Ayuda de la ventana."""

import pytest

from taludes import ayuda


def test_documentos_lista_los_existentes_y_omite_los_ausentes(tmp_path, monkeypatch):
    monkeypatch.setattr(ayuda, "carpeta", lambda: tmp_path)
    assert ayuda.documentos() == []
    (tmp_path / "Validacion_ZeroSlope.pdf").write_bytes(b"%PDF")
    (tmp_path / "Memoria_ejemplo.pdf").write_bytes(b"%PDF")
    assert [t for t, _ in ayuda.documentos()] == ["Validación del programa", "Memoria de ejemplo"]
    (tmp_path / "Revision_normativa_ZeroSlope.pdf").write_bytes(b"%PDF")
    docs = ayuda.documentos()
    assert [t for t, _ in docs] == ["Validación del programa", "Revisión normativa", "Memoria de ejemplo"]
    assert all(r.parent == tmp_path for _, r in docs)


def test_carpeta_de_desarrollo_tiene_los_tres_pdf():
    assert len(ayuda.documentos()) == 3


def test_carpeta_empaquetada(monkeypatch, tmp_path):
    monkeypatch.setattr(ayuda.rutas, "empaquetado", lambda: True)
    monkeypatch.setattr(ayuda.sys, "_MEIPASS", str(tmp_path), raising=False)
    assert ayuda.carpeta() == tmp_path / "ayuda"


# ------------------------------------------------------------------ interfaz
pytest.importorskip("PySide6")
from PySide6.QtCore import QEvent, Qt  # noqa: E402

from taludes.documento import Documento  # noqa: E402
from taludes.gui.app import App, crear_aplicacion  # noqa: E402
from taludes.proyecto import proyecto_ejemplo  # noqa: E402


@pytest.fixture
def ventana():
    qapp = crear_aplicacion()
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


def test_menu_ayuda_tiene_las_tres_acciones_antes_de_acerca_de(ventana):
    menu = [a for a in ventana.menuBar().actions() if a.text().replace("&", "") == "Ayuda"][0].menu()
    textos = [a.text() for a in menu.actions() if not a.isSeparator()]
    assert textos[:3] == ["Validación del programa", "Revisión normativa", "Memoria de ejemplo"]
    assert textos[3].startswith("Acerca de")


def test_accion_abre_el_pdf_correcto(ventana):
    abiertos = []
    ventana._abrir_archivo = abiertos.append
    ventana.acciones_ayuda[1].trigger()
    assert len(abiertos) == 1 and abiertos[0].endswith("Revision_normativa_ZeroSlope.pdf")
    assert str(ayuda.carpeta()) in abiertos[0]


def test_pdf_ausente_avisa_en_espanol(ventana, tmp_path, monkeypatch):
    monkeypatch.setattr(ayuda, "carpeta", lambda: tmp_path)
    avisos = []
    from taludes.gui import app as app_mod
    monkeypatch.setattr(app_mod.mensajes, "showerror", lambda t, m, p=None: avisos.append((t, m)))
    ventana._abrir_archivo = lambda r: pytest.fail("no debe abrir")
    ventana.acciones_ayuda[0].trigger()
    assert avisos and "No se encontró" in avisos[0][1]
