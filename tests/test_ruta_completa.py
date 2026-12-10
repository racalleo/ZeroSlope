"""Ruta completa del programa (Proyecto -> calculo.ejecutar) frente a Slide2: los cuatro casos de validación."""

import re
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "docs" / "fuentes"))

import validacion_fase8 as v8  # noqa: E402
from taludes.proyecto import Proyecto  # noqa: E402


@pytest.fixture(scope="module")
def filas():
    return v8.calcular()


def test_cada_caso_dentro_del_criterio_frente_a_slide2(filas):
    assert {f["caso"] for f in filas} == {"ACADS 1(a)", "ACADS 1(c)", "ACADS 1(d)", "Yamagami-Ueta"}
    assert len(filas) == 5                                      # Bishop en los cuatro y el ordinario en Yamagami
    for f in filas:
        assert abs(f["dif"]) <= v8.TOLERANCIA, f"{f['caso']} {f['metodo']}: {f['dif']:+.2f} %"


def test_referencias_son_las_de_los_casos(filas):
    ref = {(f["caso"], f["metodo"]): f["ref"] for f in filas}
    assert ref[("ACADS 1(c)", "Bishop simplificado")] == 1.405
    assert ref[("Yamagami-Ueta", "Ordinario (Fellenius clásica)")] == 1.278


def test_critico_1c_coincide_con_la_busqueda_de_la_fase_3(filas):
    fila = next(f for f in filas if f["caso"] == "ACADS 1(c)")
    assert abs(fila["dif3"]) <= v8.TOLERANCIA_FASE3
    # y con la cifra publicada en el documento de la fase 3
    texto = (RAIZ / "docs" / "validacion" / "fase3.md").read_text(encoding="utf-8")
    m = re.search(r"\| ACADS 1\(c\) \| Bishop simplificado \| [\d.]+ \| ([\d.]+) \|", texto)
    assert m, "no se encontró la fila de ACADS 1(c) en fase3.md"
    assert fila["fs"] == pytest.approx(float(m.group(1)), rel=0.01)


def test_documento_generado(filas):
    texto, maxima = v8.generar(filas)
    assert maxima <= v8.TOLERANCIA
    assert texto.count("| ACADS 1(c) |") == 1
    assert f"Diferencia máxima frente a Slide2: {maxima:.2f} %" in texto
    assert " · " in texto and "referencia · 100" in texto          # la multiplicación se conserva


def test_desde_modelo_conserva_el_modelo():
    caso = v8.ACADS_1C
    p = Proyecto.desde_modelo(caso["modelo"])
    m = p.a_modelo()
    assert len(m.materiales) == 3 and len(m.contactos) == 2
    assert m.y_fondo == 20.0 and m.gamma_w == 9.81
    assert [tuple(x) for x in p.superficie] == [tuple(x) for x in caso["modelo"].superficie.puntos]
    assert p.problemas() == []
