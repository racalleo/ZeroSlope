"""El PDF de revisión normativa sale del código de las normas: sus cifras no pueden discrepar."""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "docs" / "fuentes"))

import revision_normativa as rn  # noqa: E402
from latex_doc import DocumentoLatex  # noqa: E402
from taludes.motor.normas import NORMAS, nec, nsr10  # noqa: E402


def _tex():
    doc = DocumentoLatex("Revisión normativa", "prueba")
    rn.construir(doc)
    return doc.latex()


def test_contiene_cada_norma_y_sus_tablas():
    tex = _tex()
    for norma in NORMAS.values():
        assert norma.nombre.replace("&", r"\&")[:12] in tex or norma.codigo in tex
    for z in nec.ZONAS:
        assert f"{nec.Z_ZONA[z]:g}" in tex
    for perfil, fila in nec.FA.items():
        for v in fila:
            assert f"{v:g}" in tex
    for v in nsr10.IMPORTANCIA.values():
        assert f"{v:.2f}" in tex
    assert "0.336" in tex                       # kh del ejemplo NEC (zona VI, perfil D)


def test_fechas_y_direcciones_de_las_bases():
    fecha, urls = rn.fuentes("NEC")
    assert fecha == "30/11/2026" and all(u.startswith("https://") for u in urls) and len(urls) == 2
    assert rn.fuentes("CE.020")[0] == "28/11/2026"


def test_sin_separador_con_puntos():
    assert " · " not in _tex()
