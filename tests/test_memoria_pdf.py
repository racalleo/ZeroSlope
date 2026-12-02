"""Fase 7, T4: compilación real con Tectonic (se salta si no está instalado)."""

import pytest

from casos_memoria import proyecto_de, resultado_de
from taludes import memoria
from taludes.formato import fs_texto

pytestmark = pytest.mark.skipif(memoria.buscar_tectonic() is None, reason="Tectonic no está instalado")


def _texto_pdf(ruta):
    pymupdf = pytest.importorskip("pymupdf")
    with pymupdf.open(ruta) as d:
        return "\n".join(p.get_text() for p in d), len(d)


def test_generar_produce_un_pdf_con_el_texto_esperado(tmp_path):
    p, r = proyecto_de(), resultado_de()
    ruta = tmp_path / "Memoria.pdf"
    res = memoria.generar(p, r, str(ruta))
    assert res.pdf == str(ruta) and ruta.stat().st_size > 0
    texto, paginas = _texto_pdf(ruta)
    assert paginas >= 8
    assert "MEMORIA DE CÁLCULO" in texto and "Talud de ejemplo" in texto
    assert "NO CUMPLE" in texto
    for c in ("estatico", "pseudoestatico"):
        for m in ("bishop", "fellenius"):
            assert fs_texto(r.condicion_de(c).verificacion(m).fs) in texto
    assert "Todos los derechos reservados" in texto and " · " not in texto
    assert f"de {paginas}" in texto                                  # "Página x de y"


@pytest.mark.parametrize("norma", ["NSR-10", "CE.020", "Personalizada"])
def test_compila_con_otras_normas_y_nivel_resumido(tmp_path, norma):
    ruta = tmp_path / "M.pdf"
    memoria.generar(proyecto_de(norma, "circulo"), resultado_de(norma, "circulo"), str(ruta),
                    opciones=memoria.OpcionesMemoria("resumido"))
    assert ruta.stat().st_size > 0


def test_un_error_de_latex_provoca_runtime_error(tmp_path):
    tex = tmp_path / "roto.tex"
    tex.write_text(r"\documentclass{article}\begin{document}\comandoquenoexiste\end{document}", encoding="utf-8")
    with pytest.raises(RuntimeError, match="compilación LaTeX falló"):
        memoria.compilar_tex(str(tex))


def test_datos_con_caracteres_especiales_compilan(tmp_path):
    p, r = proyecto_de(), resultado_de()
    p.datos.update({"proyecto": r"Talud 50 % & $x_1$ #2 {a} ~b ^c \d", "notas": "100 % seguro\n_raro_ & {llaves}",
                    "cliente": "Ñandú S.A."})
    ruta = tmp_path / "especiales.pdf"
    memoria.generar(p, r, str(ruta))
    texto, _ = _texto_pdf(ruta)
    assert "Ñandú" in texto and "100 % seguro" in texto
