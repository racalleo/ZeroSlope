"""Fase 7, T1: rutas del programa y datos extra del documento (código, revisor, etc.) en el proyecto."""

import json
from pathlib import Path

import pytest

from taludes import rutas
from taludes.proyecto import CLAVES_DATOS, Proyecto, proyecto_ejemplo, proyecto_nuevo

EXTRAS = ("codigo", "titulo_calculista", "registro", "revisor", "numero_memoria", "revision", "plano")


def test_datos_usuario_crea_la_carpeta_bajo_localappdata(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    d = rutas.datos_usuario()
    assert d == tmp_path / "ZeroSlope" and d.is_dir()
    assert isinstance(d, Path)


def test_empaquetado_es_falso_en_desarrollo():
    assert rutas.empaquetado() is False


def test_claves_extra_en_proyecto_nuevo_y_ejemplo():
    for p in (proyecto_nuevo(), Proyecto()):
        for k in EXTRAS:
            assert p.datos[k] == ""
    ej = proyecto_ejemplo().datos
    assert ej["titulo_calculista"] == "Ing. Civil" and ej["revisor"] == "Nombre Apellido"
    assert all(ej[k] == "" for k in EXTRAS if k not in ("titulo_calculista", "revisor"))
    assert set(EXTRAS) <= set(CLAVES_DATOS)


def test_archivo_antiguo_sin_claves_extra(tmp_path):
    d = proyecto_ejemplo().a_dict()
    d["datos"] = {"proyecto": "Antiguo", "ubicacion": "Quito"}
    ruta = tmp_path / "viejo.talud"
    ruta.write_text(json.dumps(d), encoding="utf-8")
    q = Proyecto.abrir(str(ruta))
    assert q.datos["proyecto"] == "Antiguo"
    for k in EXTRAS:
        assert q.datos[k] == ""


def test_ida_y_vuelta_json_de_los_extras(tmp_path):
    p = proyecto_ejemplo()
    for k in EXTRAS:
        p.poner_dato(k, f"valor {k}")
    ruta = str(tmp_path / "t.talud")
    p.guardar(ruta)
    q = Proyecto.abrir(ruta)
    assert q.datos == p.datos and q == p


def test_poner_dato_rechaza_claves_desconocidas():
    p = proyecto_ejemplo()
    antes = p.copia()
    with pytest.raises(ValueError):
        p.poner_dato("inexistente", "x")
    assert p == antes


def test_poner_dato_guarda_texto():
    p = proyecto_ejemplo()
    p.poner_dato("revisor", "Ing. A")
    assert p.datos["revisor"] == "Ing. A"
    p.poner_dato("plano", 12)
    assert p.datos["plano"] == "12"
