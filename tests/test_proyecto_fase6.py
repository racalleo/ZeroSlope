"""Datos nuevos de la fase 6 en Proyecto: sismo y análisis (formato 1, compatible hacia atrás)."""

import json

import pytest

from taludes.proyecto import Proyecto, proyecto_ejemplo


def test_valores_por_omision():
    p = proyecto_ejemplo()
    assert p.sismo == {"datos": {}, "kv": 0.0}
    a = p.analisis
    assert a["modo"] == "busqueda" and a["circulo"] is None and a["grilla"] is None and a["tangencias"] is None
    assert a["n_dovelas"] == 30 and a["variante"] == "clasica"
    assert a["profundidad_min"] == 0.5 and a["peso_min"] == 0.0 and a["refinar"] is True


def test_ida_y_vuelta_json(tmp_path):
    p = proyecto_ejemplo()
    p.poner_sismo_dato("zona", "IV")
    p.poner_sismo_dato("perfil", "C")
    p.poner_kv(0.05)
    p.poner_analisis(modo="circulo", circulo={"xc": 20, "yc": 30, "R": 25},
                     grilla={"x_min": 0, "x_max": 40, "y_min": 12, "y_max": 30, "nx": 8, "ny": 6},
                     tangencias={"y_min": -5, "y_max": 5, "pasos": 4}, n_dovelas=40, variante="hvorslev",
                     profundidad_min=1.0, peso_min=2.0, refinar=False)
    ruta = str(tmp_path / "t.talud")
    p.guardar(ruta)
    q = Proyecto.abrir(ruta)
    assert q.sismo == p.sismo and q.analisis == p.analisis
    assert q == p
    assert q.analisis["circulo"] == {"xc": 20.0, "yc": 30.0, "R": 25.0}


def test_abrir_archivo_de_la_fase_5_da_valores_por_omision(tmp_path):
    d = proyecto_ejemplo().a_dict()
    del d["sismo"], d["analisis"]
    ruta = tmp_path / "viejo.talud"
    ruta.write_text(json.dumps(d), encoding="utf-8")
    q = Proyecto.abrir(str(ruta))
    assert q.sismo == {"datos": {}, "kv": 0.0}
    assert q.analisis == {**proyecto_ejemplo().analisis, "metodos": ["bishop", "fellenius"]}   # archivo antiguo


def test_archivo_con_analisis_invalido_se_rechaza(tmp_path):
    d = proyecto_ejemplo().a_dict()
    d["analisis"] = {"n_dovelas": 3}
    with pytest.raises(ValueError):
        Proyecto.desde_dict(d)


@pytest.mark.parametrize("kv", [-0.01, 0.51, float("nan"), float("inf"), "0.1"])
def test_kv_fuera_de_rango_no_cambia_nada(kv):
    p = proyecto_ejemplo()
    antes = p.a_dict()
    with pytest.raises(ValueError):
        p.poner_kv(kv)
    assert p.a_dict() == antes


def test_kv_valido():
    p = proyecto_ejemplo()
    p.poner_kv(0.5)
    p.poner_kv(0)
    assert p.sismo["kv"] == 0.0
    p.poner_kv(0.1)
    assert p.sismo["kv"] == 0.1


@pytest.mark.parametrize("campos", [
    {"n_dovelas": 4}, {"n_dovelas": 201}, {"n_dovelas": 30.0}, {"n_dovelas": True},
    {"variante": "otra"}, {"modo": "mixto"}, {"refinar": 1}, {"profundidad_min": -1.0}, {"peso_min": float("nan")},
    {"grilla": {"x_min": 0, "x_max": 10, "y_min": 0, "y_max": 10, "nx": 0, "ny": 3}},
    {"grilla": {"x_min": 0, "x_max": 10, "y_min": 0, "y_max": 10, "nx": 2.5, "ny": 3}},
    {"grilla": {"x_min": 10, "x_max": 0, "y_min": 0, "y_max": 10, "nx": 2, "ny": 3}},
    {"grilla": {"x_min": 0, "x_max": 10}},
    {"tangencias": {"y_min": 0, "y_max": 10, "pasos": 0}},
    {"tangencias": {"y_min": 5, "y_max": 1, "pasos": 3}},
    {"circulo": {"xc": 0, "yc": 0, "R": 0}}, {"circulo": {"xc": 0, "yc": 0}},
    {"desconocido": 1},
])
def test_poner_analisis_invalido_no_deja_el_proyecto_a_medias(campos):
    p = proyecto_ejemplo()
    antes = p.a_dict()
    with pytest.raises(ValueError):
        p.poner_analisis(**{"n_dovelas": 50, **campos})       # n_dovelas = 50 es válido: tampoco debe quedar aplicado
    assert p.a_dict() == antes


def test_poner_analisis_parcial_conserva_el_resto():
    p = proyecto_ejemplo()
    p.poner_analisis(n_dovelas=50)
    p.poner_analisis(variante="hvorslev")
    assert p.analisis["n_dovelas"] == 50 and p.analisis["variante"] == "hvorslev"
    p.poner_analisis(grilla={"x_min": 0, "x_max": 10, "y_min": 0, "y_max": 10, "nx": 1, "ny": 1})
    p.poner_analisis(grilla=None)
    assert p.analisis["grilla"] is None


def test_sismo_dato_valida_campo_y_valor():
    p = proyecto_ejemplo()                            # NEC
    p.poner_sismo_dato("zona", "V")
    assert p.sismo["datos"] == {"zona": "V"}
    with pytest.raises(ValueError):
        p.poner_sismo_dato("zona", "IX")
    with pytest.raises(ValueError):
        p.poner_sismo_dato("kh", 0.2)                 # la NEC no tiene ese campo
    with pytest.raises(ValueError):
        p.poner_sismo_dato("z_vi", 1.5)               # fuera de rango
    with pytest.raises(ValueError):
        p.poner_sismo_dato("z_vi", float("nan"))
    assert p.sismo["datos"] == {"zona": "V"}
    p.poner_sismo_dato("z_vi", 0.6)
    p.poner_sismo_dato("zona", None)                  # None borra el dato
    assert p.sismo["datos"] == {"z_vi": 0.6}


def test_cambiar_la_norma_vacia_los_datos_de_sismo():
    p = proyecto_ejemplo()
    p.poner_sismo_dato("zona", "IV")
    p.poner_kv(0.05)
    p.poner_norma("NEC")                               # misma norma: no vacía
    assert p.sismo["datos"] == {"zona": "IV"}
    p.poner_norma("Personalizada")
    assert p.sismo["datos"] == {} and p.sismo["kv"] == 0.05
    with pytest.raises(ValueError):
        p.poner_norma("XYZ")
    assert p.norma == "Personalizada"


def test_cambiar_el_pais_vacia_los_datos_si_cambia_la_norma():
    p = proyecto_ejemplo()
    p.poner_sismo_dato("zona", "IV")
    p.poner_pais("Colombia")
    assert p.norma == "NSR-10" and p.sismo["datos"] == {}
    p.poner_sismo_dato("aa", 0.25)
    p.poner_pais("Otro")
    assert p.norma == "Personalizada" and p.sismo["datos"] == {}
    p.poner_sismo_dato("kh", 0.1)
    p.poner_pais("Ecuador")                           # Personalizada es válida en Ecuador: no cambia la norma
    assert p.norma == "Personalizada" and p.sismo["datos"] == {"kh": 0.1}
    with pytest.raises(ValueError):
        p.poner_pais("Marte")
