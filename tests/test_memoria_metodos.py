"""Memoria con los métodos elegidos: teoría, resultados, dovelas, limitaciones, notación y referencias solo de ellos."""

from functools import lru_cache

import pytest

from casos_memoria import GRILLA, TANG, proyecto_de
from taludes import calculo, memoria
from taludes.memoria import OpcionesMemoria
from taludes.perfil import PerfilEmpresa

TODOS = ["bishop", "fellenius", "janbu", "spencer", "mp"]


def _proyecto(metodos):
    p = proyecto_de()
    p.poner_analisis(grilla=GRILLA, tangencias=TANG, refinar=False, metodos=metodos)
    return p


@lru_cache(maxsize=None)
def _resultado(metodos: tuple):
    return calculo.ejecutar(_proyecto(list(metodos)))


def _doc(metodos, opciones=None):
    return memoria.documento(_proyecto(list(metodos)), _resultado(tuple(metodos)), {}, opciones or OpcionesMemoria(),
                             PerfilEmpresa(), memoria.Logos())


def test_solo_morgenstern_price_no_menciona_fellenius_ni_bishop():
    t = _doc(["mp"])
    for ajeno in ("Fellenius", "Bishop", "Janbu", "Spencer (1967)"):
        assert ajeno not in t, ajeno
    assert "Morgenstern-Price" in t and "Morgenstern y Price (1965)" in t and "Fredlund y Krahn (1977)" in t
    assert r"\lambda" in t and "$E$, $X$" in t and "Variante de Fellenius" not in t


def test_solo_fellenius_y_bishop_como_antes():
    t = _doc(["fellenius", "bishop"])
    assert "Fellenius (método ordinario, 1927)" in t and "Bishop simplificado (1955)" in t
    for ajeno in ("Janbu", "Spencer", "Morgenstern", "Fredlund", r"\lambda"):
        assert ajeno not in t, ajeno


def test_cinco_metodos_estan_en_portada_teoria_resultados_y_referencias():
    t = _doc(TODOS)
    assert "Bishop simplificado, Fellenius, Janbu corregido, Spencer y Morgenstern-Price" in t
    for frag in ("Janbu corregido (1957)", "f_0", "Spencer (1967) y Morgenstern-Price (1965)", "semiseno",
                 "Janbu (1954, 1957)", "Spencer (1967)", "Krahn (2003)", r"\paragraph{Janbu corregido}",
                 r"\paragraph{Spencer}", r"\paragraph{Morgenstern-Price}", "$f_0$, $b_1$, $d/L$"):
        assert frag in t, frag


def test_anexo_trae_una_tabla_por_metodo_y_condicion_con_sus_columnas():
    r = _resultado(tuple(TODOS))
    s = memoria.anexo_dovelas(_proyecto(TODOS), r)
    assert s.count(r"\begin{longtable}") == 10
    for nombre in ("Bishop", "Fellenius", "Janbu", "Spencer", "Morgenstern-Price"):
        assert f"círculo crítico de {nombre} - condición" in s
    cab = memoria._cabecera_dovelas
    assert len(cab("tonf", "janbu", False)) == 13 and len(cab("tonf", "spencer", True)) == 16
    assert len(cab("tonf", "fellenius", False)) == 12 and len(cab("tonf", "bishop", True)) == 13


def test_veredicto_solo_con_los_metodos_calculados():
    r = _resultado(("mp",))
    cumple, fallas = memoria.veredicto(r)
    assert all("Fellenius" not in f and "Bishop" not in f for f in fallas)


pytestmark_tectonic = pytest.mark.skipif(memoria.buscar_tectonic() is None, reason="Tectonic no está instalado")


@pytestmark_tectonic
def test_pdf_con_los_cinco_metodos_compila(tmp_path):
    pymupdf = pytest.importorskip("pymupdf")
    ruta = tmp_path / "M.pdf"
    memoria.generar(_proyecto(TODOS), _resultado(tuple(TODOS)), str(ruta), perfil=PerfilEmpresa(nombre="Empresa X"),
                    carpeta_perfil=tmp_path / "perfil")
    with pymupdf.open(ruta) as d:
        texto = "\n".join(pg.get_text() for pg in d)
    for frag in ("Janbu corregido", "Spencer", "Morgenstern-Price", "Referencias"):
        assert frag in texto
