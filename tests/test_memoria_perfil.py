"""Memoria adaptable T3: preámbulo, encabezado, pie y portada parametrizados por el perfil de empresa."""

import io

import pytest
from PIL import Image

from casos_memoria import proyecto_de, resultado_de
from taludes import memoria, perfil
from taludes.memoria import Logos, OpcionesMemoria
from taludes.perfil import PALETA_ACENTO, PerfilEmpresa

PERFIL = PerfilEmpresa(nombre="Estudio Geotécnico Ejemplo S.A.", direccion="Av. Central 123", telefono="+593 2 000 0000",
                       correo="info@ejemplo.com", web="www.ejemplo.com", color_acento="#3B5B7A",
                       pie="{empresa} - {proyecto} - {anio}", papel="Carta")
LOGOS = Logos(empresa="logo_empresa.png", cliente="logo_cliente.png")
PROHIBIDOS = ("COTA CERO", "08FE75", "05B957", "zeroslope_mono", "{verde}")


def _tex(perfil_=PERFIL, logos=LOGOS, opciones=None, **cambios):
    p, r = proyecto_de(), resultado_de()
    p.datos.update(cambios)
    return memoria.documento(p, r, {}, opciones or OpcionesMemoria(), perfil_, logos)


def test_color_y_papel_del_perfil():
    t = _tex()
    assert r"\definecolor{acento}{HTML}{3B5B7A}" in t and "letterpaper" in t and "a4paper" not in t
    a4 = _tex(PerfilEmpresa())
    assert "a4paper" in a4 and "letterpaper" not in a4 and r"\definecolor{acento}{HTML}{222222}" in a4


def test_papel_de_las_opciones_manda_sobre_el_del_perfil():
    assert "a4paper" in _tex(opciones=OpcionesMemoria(papel="A4"))
    assert "letterpaper" in _tex(PerfilEmpresa(papel="A4"), opciones=OpcionesMemoria(papel="Carta"))
    with pytest.raises(ValueError):
        OpcionesMemoria(papel="Oficio")


def test_logo_en_encabezado_y_portada_o_nombre_en_texto():
    t = _tex()
    assert r"\fancyhead[L]{\includegraphics[height=0.85cm]{logo_empresa.png}}" in t
    assert t.count("logo_empresa.png") == 2 and "logo_cliente.png" in t
    sin = _tex(logos=Logos())
    assert "logo_empresa.png" not in sin and "logo_cliente.png" not in sin
    assert r"\fancyhead[L]{\textbf{Estudio Geotécnico Ejemplo S.A.}}" in sin
    assert r"{\Large\bfseries Estudio Geotécnico Ejemplo S.A.}" in sin
    vacio = _tex(PerfilEmpresa(), Logos())
    assert r"\fancyhead[L]{}" in vacio


def test_datos_de_la_empresa_en_la_portada():
    t = _tex()
    for dato in ("Av. Central 123", "+593 2 000 0000", "info@ejemplo.com", "www.ejemplo.com"):
        assert dato in t


def test_pie_con_variables_y_linea_de_zeroslope():
    t = _tex()
    assert "Estudio Geotécnico Ejemplo S.A. - Talud de ejemplo - " in t and "{empresa}" not in t
    assert "Calculado con ZeroSlope" in t
    sin = _tex(PerfilEmpresa(pie="", mostrar_zeroslope=False))
    assert "Calculado con" not in sin and r"\fancyfoot[L]{}" in sin


def test_firmas_y_tabla_de_revisiones():
    t = _tex()
    assert "Elaborado por" in t and "Revisado por" in t and "Aprobado por" in t
    assert "Ing. Revisor" in t and "REG-123" in t
    assert "Emisión para revisión" in t                          # fila por omisión
    p, r = proyecto_de(), resultado_de()
    p.poner_revisiones([{"rev": "0", "fecha": "01/01/2027", "elaboro": "A", "descripcion": "Primera"},
                        {"rev": "1", "fecha": "02/02/2027", "elaboro": "B", "descripcion": "Con 50 % y _x_"}])
    t2 = memoria.documento(p, r, {}, OpcionesMemoria(), PERFIL, LOGOS)
    assert "Primera" in t2 and r"50 \% y \_x\_" in t2 and "Emisión para revisión" not in t2


def test_sin_marca_ajena_ni_verde():
    for t in (_tex(), _tex(PerfilEmpresa(), Logos())):
        for prohibido in PROHIBIDOS:
            assert prohibido not in t
        assert " · " not in t


def test_banner_apunta_a_la_seccion_por_referencia():
    t = _tex()
    assert r"\ref{sec:resumen}" in t and r"\label{sec:resumen}" in t


@pytest.mark.parametrize("nombre,hexa", PALETA_ACENTO)
def test_cada_color_de_la_paleta_llega_al_tex(nombre, hexa):
    assert rf"\definecolor{{acento}}{{HTML}}{{{hexa.lstrip('#')}}}" in _tex(PerfilEmpresa(color_acento=hexa))


# ---------------------------------------------------------------------- compilación real
tectonic = pytest.mark.skipif(memoria.buscar_tectonic() is None, reason="Tectonic no está instalado")


def _imagen_logo(carpeta, tam=(400, 150), color=(60, 90, 120)):
    origen = carpeta / "origen.png"
    Image.new("RGB", tam, color).save(origen)
    return perfil.importar_logo(origen, carpeta / "perfil")


def _generar(tmp_path, perfil_, nombre="M", opciones=None):
    carpeta_perfil = tmp_path / "perfil"
    ruta = tmp_path / f"{nombre}.pdf"
    memoria.generar(proyecto_de(), resultado_de(), str(ruta), opciones=opciones, perfil=perfil_,
                    carpeta_perfil=carpeta_perfil)
    return ruta


def _paginas(ruta):
    pymupdf = pytest.importorskip("pymupdf")
    with pymupdf.open(ruta) as d:
        return [(round(p.rect.width), round(p.rect.height)) for p in d], "\n".join(p.get_text() for p in d)


@tectonic
@pytest.mark.parametrize("papel,tam", [("Carta", (612, 792)), ("A4", (595, 842))])
def test_pdf_real_en_carta_y_a4(tmp_path, papel, tam):
    _imagen_logo(tmp_path)
    pf = PerfilEmpresa(**{**PERFIL.__dict__, "papel": papel, "color_acento": "#3A3F44"})
    tamanos, texto = _paginas(_generar(tmp_path, pf, opciones=OpcionesMemoria("resumido")))
    assert set(tamanos) == {tam}
    assert "Estudio Geotécnico Ejemplo S.A." in texto and "Calculado con ZeroSlope" in texto
    assert "COTA CERO" not in texto


@tectonic
@pytest.mark.parametrize("hexa", [PALETA_ACENTO[0][1], PALETA_ACENTO[4][1], PALETA_ACENTO[6][1]])
def test_compila_con_tres_colores_de_la_paleta(tmp_path, hexa):
    _imagen_logo(tmp_path)
    pf = PerfilEmpresa(**{**PERFIL.__dict__, "color_acento": hexa})
    assert _generar(tmp_path, pf, opciones=OpcionesMemoria("resumido")).stat().st_size > 0


@tectonic
def test_compila_sin_logo_ni_perfil(tmp_path):
    assert _generar(tmp_path, PerfilEmpresa(), opciones=OpcionesMemoria("resumido")).stat().st_size > 0
