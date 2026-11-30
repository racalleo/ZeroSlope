import json
import math

import pytest

from taludes.motor.busqueda import OpcionesBusqueda, buscar, grilla_propuesta
from taludes.motor.modelo import Modelo
from taludes.proyecto import MaterialDatos, Proyecto, proyecto_ejemplo


def test_ida_y_vuelta_dict():
    p = proyecto_ejemplo()
    d = p.a_dict()
    assert d["formato"] == 1
    assert Proyecto.desde_dict(d) == p


def test_ida_y_vuelta_json_en_disco(tmp_path):
    p = proyecto_ejemplo()
    p.datos["proyecto"] = "Talud ñandú"
    ruta = tmp_path / "a.talud"
    p.guardar(str(ruta))
    texto = ruta.read_text(encoding="utf-8")
    assert "ñandú" in texto            # ensure_ascii=False
    assert json.loads(texto)["formato"] == 1
    assert Proyecto.abrir(str(ruta)) == p


def test_formato_desconocido_lanza():
    d = proyecto_ejemplo().a_dict()
    d["formato"] = 99
    with pytest.raises(ValueError, match="formato"):
        Proyecto.desde_dict(d)


def test_ejemplo_a_modelo():
    p = proyecto_ejemplo()
    m = p.a_modelo()
    assert isinstance(m, Modelo)
    assert len(m.materiales) == 2 and len(m.contactos) == 1
    assert m.materiales[0].nombre == "Relleno" and m.materiales[1].nombre == "Arcilla"
    assert p.problemas() == []


def test_ejemplo_datos_exactos():
    p = proyecto_ejemplo()
    assert p.superficie == [[0, 10], [12, 10], [27, 0], [45, 0]]
    assert p.contactos == [[[0, 6], [45, -2]]]
    assert p.nivel_freatico == [[0, 4], [45, -1]]
    assert p.y_fondo == -10
    assert p.asignacion == [0, 1]
    assert p.norma == "NEC" and p.condicion == "permanente"
    assert p.datos["proyecto"] == "Talud de ejemplo"
    r = p.materiales[0]
    assert (r.gamma_nat, r.gamma_sat, r.c, r.phi, r.color) == (1.80, 1.95, 1.0, 25, "#d9c27a")


def test_humo_busqueda():
    modelo = proyecto_ejemplo().a_modelo()
    grilla, tang = grilla_propuesta(modelo)
    res = buscar(modelo, grilla, tang, OpcionesBusqueda())
    fs = res.critico_bishop.bishop.fs
    assert math.isfinite(fs) and fs > 0


def test_problemas_asignacion_incorrecta():
    p = proyecto_ejemplo()
    p.asignacion = [0]
    assert p.problemas()
    p.asignacion = [0, 7]
    assert p.problemas()


def test_problemas_contactos_cruzados():
    p = proyecto_ejemplo()
    p.contactos.append([[0, 8], [45, -6]])     # cruza al contacto 1 (de 6 a -2)
    p.asignacion = [0, 1, 1]
    assert any("cruzan" in m for m in p.problemas())


def test_problemas_y_fondo_sobre_terreno():
    p = proyecto_ejemplo()
    p.y_fondo = 3.0
    assert any("y_fondo" in m for m in p.problemas())


def test_problemas_no_lanza_con_basura():
    p = proyecto_ejemplo()
    p.superficie = [[5, 1], [2, 1]]
    assert p.problemas()


def test_copia_profunda():
    p = proyecto_ejemplo()
    q = p.copia()
    q.superficie[0][1] = 99
    q.materiales[0].c = 7
    assert p.superficie[0][1] == 10 and p.materiales[0].c == 1.0
