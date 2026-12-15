from datetime import date

import pytest
from PIL import Image

from taludes import perfil
from taludes.perfil import PALETA_ACENTO, PerfilEmpresa


def _png(ruta, tam=(300, 150), modo="RGB"):
    Image.new(modo, tam, (200, 30, 30)).save(ruta)
    return ruta


def test_ida_y_vuelta(tmp_path):
    p = PerfilEmpresa(nombre="Estudio Ñandú", direccion="Calle 1", color_acento="#3B5B7A", pie="{empresa} {anio}",
                      mostrar_zeroslope=False, papel="Carta")
    perfil.guardar(p, tmp_path)
    assert perfil.cargar(tmp_path) == p


def test_ausente_y_danado(tmp_path):
    assert perfil.cargar(tmp_path / "nueva") == PerfilEmpresa()
    (tmp_path / "perfil.json").write_text("{no es json", encoding="utf-8")
    assert perfil.cargar(tmp_path) == PerfilEmpresa()
    (tmp_path / "perfil.json").write_text('{"papel": "Oficio", "color_acento": "rojo", "nombre": 5}', encoding="utf-8")
    assert perfil.cargar(tmp_path) == PerfilEmpresa()


def test_validar_color():
    assert perfil.validar_color("#3A3F44") == "#3A3F44"
    assert perfil.validar_color(" #3a3f44 ") == "#3A3F44"
    for malo in ("rojo", "#12345", "#DDDDDD", "", "#GGGGGG"):
        with pytest.raises(ValueError):
            perfil.validar_color(malo)
    for _, hexa in PALETA_ACENTO:
        assert perfil.validar_color(hexa) == hexa


def test_pie_formateado():
    p = PerfilEmpresa(nombre="Geo S.A.", pie="{empresa} - {proyecto} - {fecha} - {anio} - {otra}")
    t = perfil.pie_formateado(p, {"proyecto": "Talud 1"}, hoy=date(2026, 12, 5))
    assert t == "Geo S.A. - Talud 1 - 05/12/2026 - 2026 - {otra}"
    assert perfil.pie_formateado(PerfilEmpresa(), {}) == ""


def test_importar_png_y_quitar(tmp_path):
    carpeta = tmp_path / "perfil"
    destino = perfil.importar_logo(_png(tmp_path / "a.png"), carpeta)
    assert destino == carpeta / "logo.png" and perfil.ruta_logo(carpeta) == destino
    with Image.open(destino) as im:
        assert im.format == "PNG" and im.mode == "RGBA"
    perfil.quitar_logo(carpeta)
    assert perfil.ruta_logo(carpeta) is None
    perfil.quitar_logo(carpeta)  # idempotente


def test_importar_jpg_y_reduce(tmp_path):
    origen = tmp_path / "b.jpg"
    Image.new("RGB", (3000, 1000), (10, 10, 10)).save(origen)
    destino = perfil.importar_logo(origen, tmp_path / "p")
    with Image.open(destino) as im:
        assert im.size == (2000, 667) and im.mode == "RGBA"


def test_importar_errores(tmp_path):
    c = tmp_path / "p"
    with pytest.raises(ValueError, match="No se encontró"):
        perfil.importar_logo(tmp_path / "no.png", c)
    with pytest.raises(ValueError, match="demasiado pequeño"):
        perfil.importar_logo(_png(tmp_path / "s.png", (50, 50)), c)
    falso = tmp_path / "f.png"
    falso.write_text("hola", encoding="utf-8")
    with pytest.raises(ValueError, match="no es una imagen"):
        perfil.importar_logo(falso, c)
    grande = tmp_path / "g.png"
    grande.write_bytes(b"\0" * (8 * 1024 * 1024 + 1))
    with pytest.raises(ValueError, match="8 MB"):
        perfil.importar_logo(grande, c)
    svg = tmp_path / "l.svg"
    svg.write_text("<svg/>", encoding="utf-8")
    with pytest.raises(ValueError, match="SVG"):
        perfil.importar_logo(svg, c)
    (tmp_path / "x.gif").write_bytes(b"x")
    with pytest.raises(ValueError, match="PNG, JPG o SVG"):
        perfil.importar_logo(tmp_path / "x.gif", c)
    assert perfil.ruta_logo(c) is None


def test_importar_svg_con_convertidor(tmp_path):
    svg = tmp_path / "l.svg"
    svg.write_text("<svg/>", encoding="utf-8")
    destino = perfil.importar_logo(svg, tmp_path / "p", convertir_svg=lambda r, ancho: _png(tmp_path / "c.png"))
    assert destino.name == "logo.png"
