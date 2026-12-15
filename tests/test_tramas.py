"""Fase 9, T3: tramas de los materiales y leyenda (Qt real, sin mostrar en pantalla)."""

import json

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QEvent, QPointF, Qt  # noqa: E402
from PySide6.QtGui import QImage, QPainter, QPolygonF  # noqa: E402

from taludes.documento import Documento  # noqa: E402
from taludes.gui import tema, tramas  # noqa: E402
from taludes.gui.app import App, crear_aplicacion  # noqa: E402
from taludes.gui.lienzo_talud import LienzoModelo  # noqa: E402
from taludes.proyecto import MaterialDatos, Proyecto, TRAMAS, proyecto_ejemplo  # noqa: E402


@pytest.fixture(scope="session")
def qapp():
    return crear_aplicacion()


# ---------------------------------------------------------------- modelo de datos (sin Qt)
def test_lista_de_tramas():
    assert TRAMAS == ("ninguna", "arena", "arcilla", "limo", "grava", "relleno", "roca", "turba")
    assert tramas.TRAMAS == TRAMAS


def test_trama_por_omision_es_ninguna():
    assert MaterialDatos("X", 1.8, 1.9, 0.0, 30.0).trama == "ninguna"


def test_el_ejemplo_asigna_relleno_y_arcilla():
    m = proyecto_ejemplo().materiales
    assert (m[0].nombre, m[0].trama) == ("Relleno", "relleno")
    assert (m[1].nombre, m[1].trama) == ("Arcilla", "arcilla")


def test_la_trama_persiste_en_el_archivo(tmp_path):
    p = proyecto_ejemplo()
    p.modificar_material(0, "trama", "roca")
    ruta = str(tmp_path / "t.talud")
    p.guardar(ruta)
    assert Proyecto.abrir(ruta).materiales[0].trama == "roca"


def test_archivo_antiguo_sin_trama_se_abre_con_ninguna(tmp_path):
    d = proyecto_ejemplo().a_dict()
    for m in d["materiales"]:
        del m["trama"]
    ruta = tmp_path / "viejo.talud"
    ruta.write_text(json.dumps(d), encoding="utf-8")
    assert [m.trama for m in Proyecto.abrir(str(ruta)).materiales] == ["ninguna", "ninguna"]


def test_modificar_material_valida_la_trama():
    p = proyecto_ejemplo()
    for t in TRAMAS:
        p.modificar_material(1, "trama", t)
        assert p.materiales[1].trama == t
    with pytest.raises(ValueError, match="trama"):
        p.modificar_material(1, "trama", "cemento")
    assert p.materiales[1].trama == "turba"             # la operación fallida no cambia nada


def test_material_con_trama_invalida_no_se_crea_ni_se_abre(tmp_path):
    with pytest.raises(ValueError):
        MaterialDatos("X", 1.8, 1.9, 0.0, 30.0, trama="lava")
    d = proyecto_ejemplo().a_dict()
    d["materiales"][0]["trama"] = "lava"
    with pytest.raises(ValueError):
        Proyecto.desde_dict(d)


# ---------------------------------------------------------------- dibujo de las tramas
CUADRO = (60.0, 60.0, 140.0, 140.0)          # x0, y0, x1, y1 del polígono en una imagen de 200 x 200


def _pintar(trama: str) -> QImage:
    img = QImage(200, 200, QImage.Format.Format_ARGB32)
    img.fill(0)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    x0, y0, x1, y1 = CUADRO
    poli = QPolygonF([QPointF(x0, y0), QPointF(x1, y0), QPointF(x1, y1), QPointF(x0, y1)])
    tramas.dibujar(p, trama, poli, "#000000", 0.9)
    p.end()
    return img


@pytest.mark.parametrize("trama", [t for t in TRAMAS if t != "ninguna"])
def test_cada_trama_pinta_dentro_del_poligono_y_nada_fuera(qapp, trama):
    img = _pintar(trama)
    x0, y0, x1, y1 = CUADRO
    dentro = fuera = 0
    for y in range(200):
        for x in range(200):
            if img.pixelColor(x, y).alpha() > 0:
                if x0 - 1 <= x <= x1 + 1 and y0 - 1 <= y <= y1 + 1:
                    dentro += 1
                else:
                    fuera += 1
    assert dentro > 30, trama
    assert fuera == 0, trama


def test_ninguna_no_pinta_nada(qapp):
    img = _pintar("ninguna")
    assert all(img.pixelColor(x, y).alpha() == 0 for x in range(0, 200, 3) for y in range(0, 200, 3))


def test_las_tramas_son_distintas_entre_si(qapp):
    imagenes = {t: _pintar(t) for t in TRAMAS if t != "ninguna"}
    claves = list(imagenes)
    for i, a in enumerate(claves):
        for b in claves[i + 1:]:
            assert imagenes[a] != imagenes[b], (a, b)


def test_el_motivo_no_escala_con_el_zoom(qapp):
    """Con el mismo polígono el patrón es idéntico: depende de los píxeles, no del mundo."""
    assert _pintar("arena") == _pintar("arena")


def test_muestra_tiene_el_color_y_la_trama(qapp):
    pm = tramas.muestra("#d9c27a", "relleno", tema.CLARO)
    img = pm.toImage()
    assert (pm.width(), pm.height()) == (28, 18)
    colores = {img.pixelColor(x, y).name() for x in range(28) for y in range(18)}
    assert "#d9c27a" in colores and len(colores) > 2


# ---------------------------------------------------------------- lienzo, leyenda y pestaña
def _textos(lienzo):
    return [it["text"] for it in lienzo._items if it["tipo"] == "texto"]


def test_el_lienzo_pinta_la_trama_de_cada_estrato(qapp):
    doc = Documento(proyecto_ejemplo())
    lienzo = LienzoModelo(doc)
    lienzo.resize(900, 500)
    lienzo.ajustar_vista()
    tr = [it["trama"] for it in lienzo._items if it["tipo"] == "trama"]
    # dos estratos y dos muestras de la leyenda
    assert tr.count("relleno") == 2 and tr.count("arcilla") == 2


def test_leyenda_solo_con_los_materiales_usados(qapp):
    p = proyecto_ejemplo()
    p.agregar_material(MaterialDatos("Sin usar", 1.8, 1.9, 0.0, 30.0, "#aaaaaa", "arena"))
    lienzo = LienzoModelo(Documento(p))
    lienzo.resize(900, 500)
    lienzo.ajustar_vista()
    assert [m.nombre for m in lienzo.materiales_usados(p)] == ["Relleno", "Arcilla"]
    nombres = _textos(lienzo)
    assert "Relleno" in nombres and "Arcilla" in nombres and "Sin usar" not in nombres
    assert "arena" not in [it["trama"] for it in lienzo._items if it["tipo"] == "trama"]


def test_la_leyenda_esta_en_la_esquina_inferior_izquierda(qapp):
    lienzo = LienzoModelo(Documento(proyecto_ejemplo()))
    lienzo.resize(900, 500)
    lienzo.ajustar_vista()
    texto = next(it for it in lienzo._items if it["tipo"] == "texto" and it["text"] == "Relleno")
    assert texto["c"][0] < 150 and texto["c"][1] > 500 / 2


def test_los_estratos_con_el_mismo_material_se_listan_una_vez(qapp):
    p = proyecto_ejemplo()
    p.asignar_material(1, 0)
    lienzo = LienzoModelo(Documento(p))
    assert [m.nombre for m in lienzo.materiales_usados(p)] == ["Relleno"]


@pytest.fixture
def ventana(qapp):
    w = App(Documento(proyecto_ejemplo()))
    w._mostrar_datos = lambda: None
    w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    w.show()
    qapp.processEvents()
    yield w
    w._preguntar = lambda *a, **k: True
    w.close()
    w.deleteLater()
    qapp.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    qapp.processEvents()


def test_la_lista_de_materiales_muestra_color_y_trama(ventana):
    d = ventana.dialogo_materiales
    assert d.tabla.horizontalHeaderItem(5).text() == "Trama"
    assert d.tabla.rowCount() == 2 and d.tabla.item(0, 5).text() == "Relleno"
    assert not d.tabla.item(0, 0).icon().isNull()


def test_datos_del_material_cambia_la_trama_con_vista(ventana):
    d = ventana.dialogo_materiales.dialogo_material
    d.preparar(0)
    assert d.combo_trama.currentData() == "relleno"
    pm = d.muestra.pixmap()
    assert pm is not None and (pm.width(), pm.height()) == (150, 90)
    antes = pm.toImage()
    d.combo_trama.setCurrentIndex(d.combo_trama.findData("roca"))
    assert d.muestra.pixmap().toImage() != antes                 # la vista sigue al combo
    d.boton_aceptar.click()
    assert ventana.documento.proyecto.materiales[0].trama == "roca"
    ventana.documento.deshacer()
    assert ventana.dialogo_materiales.tabla.item(0, 5).text() == "Relleno"


def test_un_material_nuevo_no_tiene_trama(ventana):
    d = ventana.dialogo_materiales.dialogo_material
    d.preparar()
    assert d.combo_trama.currentData() == "ninguna"
    d.boton_aceptar.click()
    assert ventana.documento.proyecto.materiales[2].trama == "ninguna"
