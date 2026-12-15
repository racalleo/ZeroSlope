"""Temas de color y configuración del usuario (sin ventanas)."""

import json

from taludes import configuracion
from taludes.gui import tema


def test_los_dos_temas_definen_los_mismos_atributos():
    assert tema.atributos() == tuple(tema.OSCURO.__dataclass_fields__)
    for nombre in tema.atributos():
        assert getattr(tema.CLARO, nombre) is not None and getattr(tema.OSCURO, nombre) is not None


def test_colores_oscuros_pedidos():
    t = tema.OSCURO
    assert (t.ventana, t.tarjeta, t.campo) == ("#1e1e1e", "#262626", "#2d2d2d")
    assert t.texto == "#e6e6e6" and t.borde == "#3c3c3c"


def test_el_verde_de_marca_es_el_acento_en_los_dos():
    assert tema.VERDE == "#08FE75" and tema.VERDE_OSC == "#05B957"


def test_contraste_texto_fondo_al_menos_4_5():
    for t in (tema.CLARO, tema.OSCURO):
        pares = [(t.texto, t.ventana), (t.texto, t.tarjeta), (t.texto, t.campo), (t.texto, t.alterna),
                 (t.texto, t.encabezado), (t.texto, t.celda_fija), (t.texto, t.pestana_activa),
                 (t.pestana_texto, t.pestana), (t.seleccion_texto, t.seleccion), (t.atenuado, t.tarjeta),
                 (t.atenuado, t.ventana), (t.texto_dibujo, t.lienzo), (t.rotulo_eje, t.lienzo),
                 (t.texto_dibujo, t.tarjeta_dibujo), (t.seleccion_texto if t.nombre == "oscuro" else t.texto, t.menu_hover)]
        for estado in (t.cumple, t.nocumple, t.aviso, t.info):
            pares.append((estado[0], estado[1]))
        for fg, bg in pares:
            assert tema.contraste(fg, bg) >= 4.5, (t.nombre, fg, bg, tema.contraste(fg, bg))


def test_poner_tema_cambia_el_actual_y_avisa():
    avisos = []

    class Escucha:
        def al_cambiar(self):
            avisos.append(tema.actual().nombre)

    e = Escucha()
    tema.suscribir(e.al_cambiar)
    assert tema.actual() is tema.CLARO
    tema.poner("oscuro")
    tema.poner("oscuro")                      # sin cambio: no avisa otra vez
    tema.poner("claro")
    assert avisos == ["oscuro", "claro"]
    tema.poner("nombre raro")
    assert tema.actual() is tema.CLARO


def test_configuracion_ida_y_vuelta(tmp_path):
    ruta = tmp_path / "c.json"
    assert configuracion.guardar({"tema": "oscuro", "unidades": "kN"}, ruta)
    assert configuracion.cargar(ruta) == {"tema": "oscuro", "unidades": "kN"}


def test_configuracion_ausente_o_danada_da_los_valores_por_omision(tmp_path):
    assert configuracion.cargar(tmp_path / "no_existe.json") == configuracion.OMISION
    mala = tmp_path / "mala.json"
    mala.write_text("{esto no es json", encoding="utf-8")
    assert configuracion.cargar(mala) == configuracion.OMISION
    lista = tmp_path / "lista.json"
    lista.write_text("[1, 2]", encoding="utf-8")
    assert configuracion.cargar(lista) == configuracion.OMISION


def test_configuracion_ignora_valores_no_validos(tmp_path):
    ruta = tmp_path / "c.json"
    ruta.write_text(json.dumps({"tema": "rosa", "unidades": "libras"}), encoding="utf-8")
    assert configuracion.cargar(ruta) == configuracion.OMISION


def test_configuracion_actualizar_usa_la_ruta_por_omision():
    configuracion.actualizar(tema="oscuro")
    assert configuracion.cargar()["tema"] == "oscuro"
    configuracion.actualizar(unidades="kgf")
    assert configuracion.cargar() == {"tema": "oscuro", "unidades": "kgf"}
