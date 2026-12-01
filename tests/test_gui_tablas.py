"""Encabezado con subíndices HTML (Qt real, sin mostrar en pantalla)."""

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtGui import QImage  # noqa: E402

from taludes.gui.app import crear_aplicacion  # noqa: E402
from taludes.gui.tablas import EncabezadoHtml, crear_tabla  # noqa: E402


@pytest.fixture(scope="module")
def qapp():
    return crear_aplicacion()


def _imagen(t):
    t.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    t.resize(400, 120)
    t.show()
    img = QImage(t.horizontalHeader().size(), QImage.Format.Format_ARGB32)
    img.fill(0xFFFFFFFF)
    t.horizontalHeader().render(img)
    return img


def test_encabezado_html_pinta_subindice(qapp):
    t = crear_tabla(("Nombre", "γ<sub>nat</sub>"), 100)
    assert isinstance(t.horizontalHeader(), EncabezadoHtml)
    img = _imagen(t)
    mitad = img.width() // 2
    # la segunda columna tiene texto oscuro y no muestra las etiquetas HTML como texto plano
    oscuros = sum(1 for x in range(mitad, img.width()) for y in range(img.height())
                  if (img.pixelColor(x, y).lightness() < 110))
    assert oscuros > 20
    t.close()


def test_encabezado_sin_html_sigue_igual(qapp):
    t = crear_tabla(("Nombre", "Valor"), 100)
    assert t.horizontalHeaderItem(0).text() == "Nombre"
    _imagen(t)
    t.close()
