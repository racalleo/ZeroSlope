"""Memoria adaptable T6: las cuatro subpestañas de Memoria (Qt real, sin mostrar; nunca QT_QPA_PLATFORM=offscreen)."""

import io

import pytest

pytest.importorskip("PySide6")
from PIL import Image  # noqa: E402
from PySide6.QtCore import QEventLoop, QTimer  # noqa: E402

from casos_memoria import proyecto_de, resultado_de  # noqa: E402
from taludes import memoria, perfil  # noqa: E402
from taludes.documento import Documento  # noqa: E402
from taludes.gui import tema  # noqa: E402
from taludes.gui.app import crear_aplicacion  # noqa: E402
from taludes.gui.pestana_memoria import PestanaMemoria  # noqa: E402


@pytest.fixture(scope="session")
def qapp():
    return crear_aplicacion()


@pytest.fixture
def pest(qapp, tmp_path):
    doc = Documento(proyecto_de())
    mensajes = []
    p = PestanaMemoria(doc, mensajes.append, carpeta_perfil=tmp_path / "perfil")
    p.errores = []
    p._mostrar_error = lambda t, x, padre=None: p.errores.append(x)
    p.mensajes = mensajes
    p.show()
    qapp.processEvents()
    yield p
    p.esperar_fin()
    p.close()
    p.deleteLater()
    qapp.processEvents()


def _png(ruta, tam=(300, 120), color=(40, 80, 120)):
    Image.new("RGB", tam, color).save(ruta)
    return str(ruta)


def _esperar(condicion, limite_ms=120000):
    bucle = QEventLoop()
    reloj = QTimer()
    reloj.timeout.connect(lambda: bucle.quit() if condicion() else None)
    reloj.start(20)
    QTimer.singleShot(limite_ms, bucle.quit)
    bucle.exec()
    reloj.stop()
    assert condicion()


def test_hay_cuatro_subpestanas(pest):
    nombres = [pest.subpestanas.tabText(i) for i in range(pest.subpestanas.count())]
    assert nombres == ["Empresa", "Documento", "Textos y adjuntos", "Contenido y generación"]


# ---------------------------------------------------------------------- Empresa
def test_elegir_logo_guarda_y_muestra(pest, tmp_path):
    e = pest.sub_empresa
    e._pedir_logo = lambda *a: _png(tmp_path / "logo_origen.png")
    e.elegir_logo()
    assert (tmp_path / "perfil" / "logo.png").is_file()
    assert e.vista_logo.pixmap() is not None and not e.vista_logo.pixmap().isNull()
    assert e.boton_quitar_logo.isEnabled()
    e.quitar_logo()
    assert not (tmp_path / "perfil" / "logo.png").exists() and not e.boton_quitar_logo.isEnabled()


def test_logo_invalido_muestra_el_error_sin_guardar(pest, tmp_path):
    e = pest.sub_empresa
    e._pedir_logo = lambda *a: _png(tmp_path / "chico.png", (40, 40))
    e.elegir_logo()
    assert pest.errores and "demasiado pequeño" in pest.errores[0]
    assert not (tmp_path / "perfil" / "logo.png").exists()


def test_color_invalido_no_cambia_el_perfil(pest, tmp_path):
    e = pest.sub_empresa
    antes = perfil.cargar(tmp_path / "perfil").color_acento
    e.campo_color.setText("#DDDDDD")
    e.campo_color.textEdited.emit("#DDDDDD")
    assert e.estado_color.isVisibleTo(e) and "claro" in e.estado_color.text()
    assert e.perfil.color_acento == antes and perfil.cargar(tmp_path / "perfil").color_acento == antes
    e.campo_color.textEdited.emit("#3b5b7a")
    assert perfil.cargar(tmp_path / "perfil").color_acento == "#3B5B7A"
    assert not e.estado_color.isVisibleTo(e)


def test_el_perfil_se_guarda_al_instante_y_no_marca_el_proyecto(pest, tmp_path):
    e = pest.sub_empresa
    doc = pest.documento
    assert not doc.modificado and not doc.puede_deshacer
    e.campos["nombre"].textEdited.emit("Mi Empresa S.A.")
    e.campo_pie.textEdited.emit("{empresa} - {anio}")
    e.casilla_zeroslope.setChecked(False)
    e.combo_papel.setCurrentIndex(e.combo_papel.findData("Carta"))
    e.muestras[3].click()
    p = perfil.cargar(tmp_path / "perfil")
    assert (p.nombre, p.pie, p.mostrar_zeroslope, p.papel, p.color_acento) == (
        "Mi Empresa S.A.", "{empresa} - {anio}", False, "Carta", perfil.PALETA_ACENTO[3][1])
    assert not doc.modificado and not doc.puede_deshacer


def test_el_perfil_guardado_se_carga_al_abrir(qapp, tmp_path):
    carpeta = tmp_path / "perfil"
    perfil.guardar(perfil.PerfilEmpresa(nombre="Guardada", papel="Carta", color_acento="#6B2D3C"), carpeta)
    p = PestanaMemoria(Documento(proyecto_de()), lambda *_: None, carpeta_perfil=carpeta)
    assert p.sub_empresa.campos["nombre"].text() == "Guardada" and p.sub_empresa.combo_papel.currentData() == "Carta"
    assert p.sub_empresa.campo_color.text() == "#6B2D3C"
    p.deleteLater()


# ---------------------------------------------------------------------- Documento
def test_logo_del_cliente_y_deshacer(pest, tmp_path):
    d = pest.sub_documento
    d._pedir_imagen = lambda *a: _png(tmp_path / "cli.png")
    d.elegir_logo_cliente()
    assert pest.documento.proyecto.memoria["logo_cliente"] is not None and pest.documento.modificado
    assert not d.vista_cliente.pixmap().isNull()
    pest.documento.deshacer()
    assert pest.documento.proyecto.memoria["logo_cliente"] is None


def test_tabla_de_revisiones_editable(pest):
    d = pest.sub_documento
    d.agregar_revision()
    d.agregar_revision()
    assert d.tabla.rowCount() == 2
    d.tabla.item(1, 3).setText("Segunda emisión")
    assert pest.documento.proyecto.memoria["revisiones"][1]["descripcion"] == "Segunda emisión"
    d.tabla.setCurrentCell(0, 0)
    d.borrar_revision()
    assert [f["descripcion"] for f in pest.documento.proyecto.memoria["revisiones"]] == ["Segunda emisión"]
    pest.documento.deshacer()
    assert len(pest.documento.proyecto.memoria["revisiones"]) == 2 and d.tabla.rowCount() == 2


# ---------------------------------------------------------------------- Textos y adjuntos
def test_alcance_muestra_el_texto_base_y_se_restaura(pest):
    t = pest.sub_textos
    base = memoria.alcance_base(pest.documento.proyecto, None)
    assert t.texto_alcance.toPlainText() == base and not t.boton_restaurar.isEnabled()
    t.texto_alcance.setPlainText("Mi alcance propio.")
    assert pest.documento.proyecto.memoria["alcance"] == "Mi alcance propio." and t.boton_restaurar.isEnabled()
    t.restaurar_alcance()
    assert pest.documento.proyecto.memoria["alcance"] is None and t.texto_alcance.toPlainText() == base
    pest.documento.deshacer()
    assert pest.documento.proyecto.memoria["alcance"] == "Mi alcance propio."


def test_observaciones_y_deshacer(pest):
    t = pest.sub_textos
    t.texto_observaciones.setPlainText("Observación final")
    assert pest.documento.proyecto.memoria["observaciones"] == "Observación final"
    pest.documento.deshacer()
    assert pest.documento.proyecto.memoria["observaciones"] == "" and t.texto_observaciones.toPlainText() == ""


def test_adjuntos_agregar_renombrar_mover_quitar(pest, tmp_path):
    t = pest.sub_textos
    for nombre in ("uno", "dos"):
        t._pedir_imagen = lambda *a, n=nombre: _png(tmp_path / f"{n}.png")
        t.agregar_adjunto()
    m = lambda: [a["titulo"] for a in pest.documento.proyecto.memoria["adjuntos"]]  # noqa: E731
    assert m() == ["uno", "dos"] and t.lista.count() == 2
    t.lista.item(0).setText("Planta")
    assert m() == ["Planta", "dos"]
    t.lista.setCurrentRow(0)
    t.mover(1)
    assert m() == ["dos", "Planta"] and t.lista.currentRow() == 1
    t.quitar()
    assert m() == ["dos"] and t.lista.count() == 1
    pest.documento.deshacer()
    assert m() == ["dos", "Planta"]


def test_adjunto_invalido_muestra_error_en_espanol(pest, tmp_path):
    t = pest.sub_textos
    malo = tmp_path / "malo.png"
    malo.write_text("no es imagen")
    t._pedir_imagen = lambda *a: str(malo)
    t.agregar_adjunto()
    assert pest.errores and "imagen" in pest.errores[0] and pest.documento.proyecto.memoria["adjuntos"] == []


# ---------------------------------------------------------------------- Contenido y tema
def test_las_opciones_incluyen_papel_y_secciones(pest):
    c = pest.sub_contenido
    assert pest.opciones().papel is None
    c.combo_papel.setCurrentIndex(c.combo_papel.findData("Carta"))
    c.casilla_listas.setChecked(False)
    c.casilla_adjuntos.setChecked(False)
    o = pest.opciones()
    assert o.papel == "Carta" and not o.incluir_listas and not o.incluir_adjuntos and o.incluir_limitaciones


def test_las_subpestanas_siguen_el_tema(pest):
    tema.poner("oscuro")
    assert tema.OSCURO.atenuado in pest.indice.text()
    tema.poner("claro")
    assert tema.CLARO.atenuado in pest.indice.text()


# ---------------------------------------------------------------------- generación con perfil
@pytest.mark.skipif(memoria.buscar_tectonic() is None, reason="Tectonic no está instalado")
def test_generar_con_el_perfil_de_prueba(pest, tmp_path):
    pymupdf = pytest.importorskip("pymupdf")
    e = pest.sub_empresa
    e._pedir_logo = lambda *a: _png(tmp_path / "l.png")
    e.elegir_logo()
    e.campos["nombre"].textEdited.emit("Estudio de Prueba del Perfil")
    pest.documento.poner_resultado(resultado_de())
    destino = tmp_path / "Memoria.pdf"
    pest._pedir_guardar = lambda *a: str(destino)
    pest._preguntar = lambda *a, **k: False
    pest.sub_contenido.combo_nivel.setCurrentIndex(pest.sub_contenido.combo_nivel.findData("resumido"))
    pest.generar()
    _esperar(lambda: not pest.generando)
    assert destino.exists()
    with pymupdf.open(destino) as d:
        texto = "\n".join(p.get_text() for p in d)
    assert "Estudio de Prueba del Perfil" in texto and "COTA CERO" not in texto
