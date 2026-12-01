"""Fase 7, T5: figuras de la memoria (Qt real, sin mostrar en pantalla; nunca QT_QPA_PLATFORM=offscreen)."""

import os

import pytest

pytest.importorskip("PySide6")
from PySide6.QtGui import QImage  # noqa: E402

from casos_memoria import proyecto_de, resultado_de  # noqa: E402
from taludes import memoria  # noqa: E402
from taludes.gui import figuras  # noqa: E402
from taludes.gui.app import crear_aplicacion  # noqa: E402


@pytest.fixture(scope="session")
def qapp():
    return crear_aplicacion()


CRITICOS = [f"critico_{c}_{m}" for c in ("estatico", "pseudoestatico") for m in ("bishop", "fellenius")]
MAPAS = [k.replace("critico_", "mapa_") for k in CRITICOS]


def _dimensiones(ruta):
    img = QImage(ruta)
    return img.width(), img.height()


def test_modo_busqueda_crea_modelo_criticos_y_mapas(qapp, tmp_path):
    figs = figuras.generar_figuras(proyecto_de(), resultado_de(), str(tmp_path))
    assert sorted(figs) == sorted(["modelo", *CRITICOS, *MAPAS])
    esperado = (int(figuras.ANCHO * figuras.ESCALA), int(figuras.ALTO * figuras.ESCALA))
    for clave, ruta in figs.items():
        assert os.path.getsize(ruta) > 0 and os.path.basename(ruta) == clave + ".png"
        assert _dimensiones(ruta) == esperado


def test_modo_circulo_no_crea_mapas(qapp, tmp_path):
    figs = figuras.generar_figuras(proyecto_de(modo="circulo"), resultado_de(modo="circulo"), str(tmp_path))
    assert sorted(figs) == sorted(["modelo", *CRITICOS])
    assert not [f for f in os.listdir(tmp_path) if f.startswith("mapa_")]


def test_sin_mapas_si_la_opcion_lo_pide(qapp, tmp_path):
    figs = figuras.generar_figuras(proyecto_de(), resultado_de(), str(tmp_path),
                                   memoria.OpcionesMemoria(incluir_mapa=False))
    assert sorted(figs) == sorted(["modelo", *CRITICOS])


def test_las_figuras_no_tienen_la_marca_de_agua_y_el_fondo_es_blanco(qapp, tmp_path):
    figs = figuras.generar_figuras(proyecto_de(), resultado_de(), str(tmp_path))
    img = QImage(figs["modelo"])
    # esquina superior izquierda: fondo blanco del lienzo, sin la marca de agua tenue
    assert img.pixelColor(2, 2).name() == "#ffffff"
    assert img.pixelColor(img.width() // 2, 2).name() == "#ffffff"


def test_no_toca_el_proyecto_original(qapp, tmp_path):
    p, r = proyecto_de(), resultado_de()
    antes = p.copia()
    figuras.generar_figuras(p, r, str(tmp_path))
    assert p == antes


def test_se_puede_generar_dos_veces_en_la_misma_carpeta(qapp, tmp_path):
    for _ in range(2):
        figs = figuras.generar_figuras(proyecto_de(), resultado_de(), str(tmp_path))
        assert os.path.exists(figs["modelo"])
