"""Iconos propios de la barra: existen todos, se pintan con el color del tema y siguen al tema."""

import re

import pytest

pytest.importorskip("PySide6")

from taludes.gui import iconos, tema  # noqa: E402
from taludes.gui.app import crear_aplicacion  # noqa: E402

NECESARIOS = ("nuevo", "abrir", "guardar", "deshacer", "rehacer", "materiales", "estratos", "sismo", "opciones",
              "cargas", "modelo", "calcular", "cancelar", "resultados", "dovelas", "memoria", "zoom_mas", "zoom_menos",
              "ajustar", "seleccionar", "superficie", "contacto", "freatico", "carga_puntual", "carga_distribuida",
              "borrar", "grilla")


@pytest.fixture(scope="session")
def qapp():
    return crear_aplicacion()


def test_estan_todos_los_iconos():
    assert set(NECESARIOS) == set(iconos.nombres())


@pytest.mark.parametrize("nombre", NECESARIOS)
def test_svg_de_linea_de_24_con_un_solo_color(nombre):
    s = (iconos.CARPETA / f"{nombre}.svg").read_text(encoding="utf-8")
    assert 'viewBox="0 0 24 24"' in s and 'stroke-width="1.6"' in s
    assert not re.findall(r"#[0-9a-fA-F]{3,6}", s)               # el color lo pone el tema


def _colores(pm) -> set[str]:
    img = pm.toImage()
    return {img.pixelColor(x, y).name() for x in range(img.width()) for y in range(img.height())
            if img.pixelColor(x, y).alpha() > 230}


@pytest.mark.parametrize("t", (tema.CLARO, tema.OSCURO))
def test_se_pintan_con_el_color_del_tema(qapp, t):
    for nombre in NECESARIOS:
        assert t.texto in _colores(iconos.pixmap(nombre, t.texto, 48)), nombre


def test_marcado_en_negro_y_deshabilitado_en_gris(qapp):
    from PySide6.QtCore import QSize
    from PySide6.QtGui import QIcon
    ic = iconos.icono("superficie", tema.OSCURO)
    tam = QSize(48, 48)
    assert "#000000" in _colores(ic.pixmap(tam, QIcon.Mode.Normal, QIcon.State.On))
    assert tema.OSCURO.texto in _colores(ic.pixmap(tam, QIcon.Mode.Normal, QIcon.State.Off))
    assert tema.OSCURO.texto_deshab in _colores(ic.pixmap(tam, QIcon.Mode.Disabled, QIcon.State.Off))


def test_icono_inexistente(qapp):
    with pytest.raises(ValueError):
        iconos.pixmap("nada", "#000000")
