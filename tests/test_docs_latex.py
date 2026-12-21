"""Convertidor de Markdown a LaTeX de docs/fuentes/latex_doc.py (validación y revisión normativa en PDF)."""

import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "docs" / "fuentes"))

import latex_doc  # noqa: E402
from latex_doc import inline, markdown, separadores  # noqa: E402


def test_encabezados_y_desplazamiento():
    md = "# Uno\n\n## Dos\n\n### Tres\n"
    assert markdown(md).splitlines()[0] == r"\section{Uno}"
    assert r"\subsection{Dos}" in markdown(md)
    d = markdown(md, desplazar=1)
    assert r"\subsection{Uno}" in d and r"\paragraph{Dos}" in d and r"\paragraph{Tres}" in d


def test_escapes_de_caracteres_especiales():
    t = inline("50 % & 5 $ # a_ {x} `a_b`")
    for esperado in (r"\%", r"\&", r"\$", r"\#", r"\_", r"\{x\}"):
        assert esperado in t


def test_subindices_en_texto_plano():
    assert r"_{\mathrm{ST}}" in inline("K_ST/a_max")


def test_simbolos_a_modo_matematico():
    t = inline("φ' ≤ 3 % y Δl ≥ γ")
    assert r"\phi" in t and r"\leq" in t and r"\Delta" in t and r"\geq" in t and r"\gamma" in t


def test_negrita_y_codigo():
    t = inline("Texto **fuerte** y `docs/fuentes/a_b.py`")
    assert r"\textbf{fuerte}" in t
    assert r"\ttfamily" in t and r"\_" in t


def test_parrafos_y_listas():
    tex = markdown("Una línea\nsigue aquí.\n\nOtro párrafo.\n\n- uno\n- dos\n\n1. a\n2. b\n")
    assert "Una línea sigue aquí." in tex
    assert tex.count(r"\item") == 4
    assert r"\begin{itemize}" in tex and r"\begin{enumerate}" in tex


def test_tabla_con_cabecera_y_filas():
    md = "| Caso | FS | Diferencia (%) |\n|---|---|---|\n| ACADS 1(a) | 0.986 | -0.12 |\n| Maple | 1.7755 | +0.00 |\n"
    tex = markdown(md)
    assert r"\begin{longtable}" in tex and r"\endhead" in tex
    assert tex.count(r"\\") >= 3          # cabecera y dos filas
    assert r"\textbf{Caso}" in tex and "ACADS 1(a)" in tex
    assert r"\raggedleft" not in tex.split("longtable}")[1].split("p{")[1]   # texto a la izquierda
    # columnas numéricas centradas; los anchos suman como máximo el ancho útil
    anchos = [float(x) for x in __import__("re").findall(r"p\{([\d.]+)cm\}", tex)]
    assert len(anchos) == 3 and sum(anchos) < latex_doc.ANCHO_UTIL_CM


def test_tabla_muchas_columnas_usa_letra_pequena():
    n = 9
    md = "| " + " | ".join(f"c{j}" for j in range(n)) + " |\n|" + "---|" * n + "\n| " + " | ".join("1" for _ in range(n)) + " |\n"
    assert r"\scriptsize" in markdown(md)


def test_imagen_se_registra(tmp_path):
    (tmp_path / "f.png").write_bytes(b"x")
    imgs = []
    tex = markdown("![Figura de prueba](f.png)\n", tmp_path, imagenes=imgs)
    assert len(imgs) == 1 and imgs[0][0].endswith("f.png") and imgs[0][1] in tex
    assert r"\caption{Figura de prueba}" in tex


@pytest.mark.parametrize("texto,conserva", [
    ("(programa - referencia) / referencia · 100", True),
    ("kh = 0.336 = 0.6 · Z 0.5 · Fa 1.12", True),
    ("Maple · PUCE · Slide2", False),
])
def test_separador_frente_a_multiplicacion(texto, conserva):
    assert (" · " in separadores(texto)) == conserva


def test_resultado_sin_separador_con_puntos():
    md = "# T\n\nFuente: Rocscience · Verification Manual · problema 17.\n\n| A | B |\n|---|---|\n| x · y | 2 |\n"
    tex = markdown(md)
    assert " · " not in tex
    assert " - " in tex or "Rocscience - Verification" in tex


def test_documento_completo_sin_separador():
    doc = latex_doc.DocumentoLatex("Validación", "Prueba")
    doc.seccion("Intro")
    doc.texto("# Caso\n\nA · B\n")
    tex = doc.latex()
    assert r"\begin{document}" in tex and "COTA CERO" in tex and " · " not in tex
    assert r"\tableofcontents" in tex


def test_archivo_md_omite_titulo_y_linea_generado_por(tmp_path):
    md = tmp_path / "v.md"
    md.write_text("# Titulo\n\nGenerado por `x.py`. Diferencia = a.\nResto de la primera linea.\n\nSegundo parrafo.\n",
                  encoding="utf-8")
    doc = latex_doc.DocumentoLatex("T", "S", [])
    doc.archivo_md(md, desplazar=0, sin_titulo=True)
    tex = "\n".join(doc.cuerpo)
    assert "Generado por" not in tex and "Segundo parrafo" in tex
