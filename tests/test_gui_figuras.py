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


def test_escala_de_texto_agranda_las_etiquetas(qapp):
    from taludes.documento import Documento
    from taludes.gui.lienzo_talud import LienzoModelo
    lienzo = LienzoModelo(Documento(proyecto_de()))
    try:
        assert lienzo.escala_texto == 1.0                       # en pantalla no cambia
        item = {"c": [0, 0], "text": "Etiqueta de prueba", "font": ("Segoe UI", 8), "anchor": "nw"}
        ancho1 = lienzo._caja_texto(item).width()
        lienzo.escala_texto = figuras.ESCALA_TEXTO
        assert lienzo._caja_texto(item).width() == pytest.approx(ancho1 * figuras.ESCALA_TEXTO, rel=0.12)
        assert lienzo._caja_texto(item).width() > ancho1 * 1.5
    finally:
        lienzo.deleteLater()


def test_las_figuras_usan_texto_ampliado_y_tema_claro(qapp, tmp_path, monkeypatch):
    vistas = []
    original = figuras._preparar

    def espia(lienzo):
        r = original(lienzo)
        vistas.append((lienzo.escala_texto, lienzo.tema_fijo))
        return r
    monkeypatch.setattr(figuras, "_preparar", espia)
    figs = figuras.generar_figuras(proyecto_de(), resultado_de(), str(tmp_path))
    assert vistas and all(e == figuras.ESCALA_TEXTO and t is figuras.CLARO for e, t in vistas)
    assert _dimensiones(figs["modelo"]) == (int(figuras.ANCHO * figuras.ESCALA), int(figuras.ALTO * figuras.ESCALA))


@pytest.mark.parametrize("escala_mundo", [17.0, 21.3, 24.0])
def test_los_numeros_de_los_ejes_no_salen_cortados(qapp, escala_mundo):
    from taludes.documento import Documento
    from taludes.gui.lienzo_talud import LienzoModelo
    lienzo = LienzoModelo(Documento(proyecto_de()))
    try:
        figuras._preparar(lienzo)
        v = lienzo.vista
        v.escala, v.x0, v.y0 = escala_mundo, -5.0, -12.0
        # el borde derecho cae justo sobre una línea de la grilla (el caso que cortaba el último número)
        v.x0 = 48.0 - v.ancho / v.escala
        lienzo.delete("all")
        lienzo._dibujar_grilla(proyecto_de())
        textos = [it for it in lienzo._items if it["tipo"] == "texto"]
        assert textos
        for it in textos:
            caja = lienzo._caja_texto(it)
            assert caja.left() >= 0 and caja.right() <= v.ancho and caja.top() >= 0 and caja.bottom() <= v.alto, it["text"]
    finally:
        lienzo.close()
        lienzo.deleteLater()
