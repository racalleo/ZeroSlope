"""Memoria adaptable T4: alcance, listas, limitaciones, observaciones, adjuntos y anexo de dovelas."""

import io

import pytest
from PIL import Image

from casos_memoria import proyecto_de, resultado_de
from taludes import memoria
from taludes.memoria import Logos, OpcionesMemoria, parrafos
from taludes.perfil import PerfilEmpresa


def _png(color=(120, 60, 60), tam=(300, 200)) -> bytes:
    b = io.BytesIO()
    Image.new("RGB", tam, color).save(b, format="PNG")
    return b.getvalue()


def _doc(p=None, opciones=None, logos=None):
    return memoria.documento(p or proyecto_de(), resultado_de(), {}, opciones or OpcionesMemoria(), PerfilEmpresa(),
                             logos or Logos())


# ---------------------------------------------------------------------- texto del usuario
def test_parrafos_separa_listas_y_saltos():
    t = parrafos("Primera línea\nsegunda\n\nOtro párrafo\n- uno\n- dos")
    assert r"Primera línea \\ segunda" in t and "\n\n" in t
    assert t.count(r"\item") == 2 and r"\begin{itemize}" in t and "Otro párrafo" in t
    assert parrafos("") == "" and parrafos("   \n\n  ") == ""


def test_parrafos_escapa_los_especiales():
    t = parrafos(r"a & b % c $ d # e _ f { g } h ~ i ^ j \ k")
    for esc in (r"\&", r"\%", r"\$", r"\#", r"\_", r"\{", r"\}", r"\textasciitilde{}", r"\textasciicircum{}",
                r"\textbackslash{}"):
        assert esc in t


def test_alcance_base_y_editable():
    p = proyecto_de()
    assert "Esta memoria presenta el análisis" in _doc(p)
    p.poner_memoria_texto("alcance", "Alcance propio.\n\n- punto 1\n- punto 2 & 50 %")
    t = _doc(p)
    assert "Alcance propio." in t and "Esta memoria presenta el análisis" not in t
    assert "punto 2 \\& 50 \\%" in t
    assert "Esta memoria presenta" in memoria.alcance_base(p, resultado_de())


def test_observaciones_en_las_conclusiones():
    p = proyecto_de()
    assert r"\subsection{Observaciones}" not in _doc(p)
    p.poner_memoria_texto("observaciones", "Se recomienda monitoreo.\n- inclinómetro")
    t = _doc(p)
    assert r"\subsection{Observaciones}" in t and "Se recomienda monitoreo." in t
    assert t.index(r"\subsection{Observaciones}") > t.index(r"\label{sec:resumen}")


# ---------------------------------------------------------------------- listas y limitaciones
def test_listas_de_figuras_y_tablas_segun_opcion():
    con = _doc()
    assert r"\listoffigures" in con and r"\listoftables" in con
    sin = _doc(opciones=OpcionesMemoria(incluir_listas=False))
    assert r"\listoffigures" not in sin and r"\listoftables" not in sin


def test_limitaciones_con_hechos_del_programa():
    t = _doc()
    assert "Limitaciones y responsabilidad del profesional" in t
    for hecho in ("superficies de falla circulares", "Fellenius", "grietas de tracción", "refuerzo",
                  "pseudo-estática", "de servicio", "nivel freático", "responsabilidad del profesional"):
        assert hecho in t
    assert t.index("Limitaciones y responsabilidad") < t.index(r"\label{sec:resumen}")
    assert "Limitaciones y responsabilidad" not in _doc(opciones=OpcionesMemoria(incluir_limitaciones=False))


def test_limitaciones_dicen_quien_define_kh():
    p = proyecto_de("CE.020")
    r = resultado_de("CE.020")
    t = memoria.sec_limitaciones(p, r)
    assert "definió" in t and "CE.020" in t
    assert "NEC" in memoria.sec_limitaciones(proyecto_de(), resultado_de())


# ---------------------------------------------------------------------- adjuntos
def test_adjuntos_con_leyendas_figura_a():
    p = proyecto_de()
    logos = Logos(adjuntos=[("adjunto_1.png", "Planta del sitio"), ("adjunto_2.jpg", "Corte & perfil")])
    t = _doc(p, logos=logos)
    assert "Documentos adjuntos" in t and "Figura A1:" in t and "Figura A2:" in t
    assert "Planta del sitio" in t and r"Corte \& perfil" in t and "adjunto_2.jpg" in t
    assert t.count(r"\addcontentsline{lof}{figure}") == 2         # los adjuntos salen en la lista de figuras
    assert r"{Figura A1: Planta del sitio}" in t and r"{Figura A2: Corte \& perfil}" in t
    assert "Documentos adjuntos" not in _doc(p, OpcionesMemoria(incluir_adjuntos=False), logos)
    assert "Documentos adjuntos" not in _doc(p)                     # sin adjuntos no hay anexo


# ---------------------------------------------------------------------- anexo de dovelas
def test_dovelas_completas_en_anexo_con_12_columnas_y_totales():
    t = _doc()
    assert "Tablas de dovelas" in t and t.count(r"\begin{longtable}") == 4   # 2 métodos x 2 condiciones
    ncol = memoria._cabecera_dovelas()
    assert len(ncol) == 13                                         # n + 12 columnas de datos
    assert t.count(r"\rowcolor{grisclaro}") == 4
    assert t.index("Tablas de dovelas") > t.index(r"\section{Referencias}")


def test_resumido_no_trae_la_tabla_completa():
    t = _doc(opciones=OpcionesMemoria("resumido"))
    assert r"\begin{longtable}" not in t and "Tablas de dovelas" not in t and "Totales de las" in t
    sin = _doc(opciones=OpcionesMemoria(incluir_dovelas=False))
    assert "Tablas de dovelas" not in sin and "Totales de las" not in sin


# ---------------------------------------------------------------------- escritura de imágenes y PDF real
def test_generar_escribe_logos_y_adjuntos(tmp_path):
    p = proyecto_de()
    p.poner_logo_cliente(_png())
    p.agregar_adjunto(_png(), "Foto")
    carpeta_perfil = tmp_path / "perfil"
    from taludes import perfil as pf
    origen = tmp_path / "o.png"
    Image.new("RGB", (300, 120), (10, 10, 10)).save(origen)
    pf.importar_logo(origen, carpeta_perfil)
    res = memoria.generar(p, resultado_de(), str(tmp_path / "M.pdf"), compilar=False,
                          perfil=PerfilEmpresa(nombre="Empresa"), carpeta_perfil=carpeta_perfil)
    arch = tmp_path / "M_archivos"
    for nombre in ("logo_empresa.png", "logo_cliente.png", "adjunto_1.png"):
        assert (arch / nombre).is_file()
    tex = open(res.tex, encoding="utf-8").read()
    assert "logo_empresa.png" in tex and "adjunto_1.png" in tex and "Figura A1:" in tex


pytestmark_tectonic = pytest.mark.skipif(memoria.buscar_tectonic() is None, reason="Tectonic no está instalado")


@pytestmark_tectonic
def test_pdf_de_punta_a_punta_con_todo(tmp_path):
    pymupdf = pytest.importorskip("pymupdf")
    from taludes import perfil as pf
    p = proyecto_de()
    p.poner_logo_cliente(_png((20, 80, 20)))
    p.agregar_adjunto(_png(), "Planta del sitio de prueba")
    p.poner_memoria_texto("alcance", "Alcance de prueba del profesional.")
    p.poner_memoria_texto("observaciones", "Observación final de prueba.")
    carpeta_perfil = tmp_path / "perfil"
    origen = tmp_path / "o.png"
    Image.new("RGB", (400, 150), (30, 60, 90)).save(origen)
    pf.importar_logo(origen, carpeta_perfil)
    perfil = PerfilEmpresa(nombre="Estudio Geotécnico Ejemplo S.A.", pie="{empresa} - {anio}", color_acento="#2F5D50")
    ruta = tmp_path / "Memoria.pdf"
    memoria.generar(p, resultado_de(), str(ruta), perfil=perfil, carpeta_perfil=carpeta_perfil)
    with pymupdf.open(ruta) as d:
        texto = "\n".join(pg.get_text() for pg in d)
    for esperado in ("Estudio Geotécnico Ejemplo S.A.", "Calculado con ZeroSlope", "Figura A1", "Planta del sitio de prueba",
                     "Alcance de prueba del profesional.", "Observación final de prueba.", "Índice de figuras",
                     "Índice de tablas", "Limitaciones y responsabilidad", "Tablas de dovelas", "Aprobado por"):
        assert esperado in texto, esperado
    assert "COTA CERO" not in texto and " · " not in texto


@pytestmark_tectonic
@pytest.mark.parametrize("papel, corto, largo", [("A4", 595, 842), ("Carta", 612, 792)])
def test_anexo_de_dovelas_en_paginas_horizontales(tmp_path, papel, corto, largo):
    pymupdf = pytest.importorskip("pymupdf")
    ruta = tmp_path / "M.pdf"
    memoria.generar(proyecto_de(), resultado_de(), str(ruta), perfil=PerfilEmpresa(nombre="Empresa X", papel=papel),
                    carpeta_perfil=tmp_path / "perfil")
    with pymupdf.open(ruta) as d:
        textos = [pg.get_text() for pg in d]
        inicio = max(i for i, t in enumerate(textos) if "Tablas de dovelas" in t)   # la primera es el índice
        for i, pg in enumerate(d):
            ancho, alto = (largo, corto) if i >= inicio else (corto, largo)
            assert abs(pg.rect.width - ancho) < 1.5 and abs(pg.rect.height - alto) < 1.5, i
            assert pg.rotation == 0
        for i in range(inicio, d.page_count):                       # encabezado y pie derechos en la horizontal
            assert "Empresa X" in textos[i] and f"Página {i + 1} de {d.page_count}" in textos[i]
            numero = d[i].search_for(f"Página {i + 1} de")[0]
            assert numero.x1 > largo - 120 and numero.y0 > corto - 70
