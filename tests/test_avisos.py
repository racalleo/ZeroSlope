"""Fase 9, T5: avisos sin repetir, estado global de una condición y ampliación de la grilla (sin Qt)."""

from dataclasses import replace
from types import SimpleNamespace

import pytest

from casos_memoria import proyecto_de, resultado_de
from taludes import avisos
from taludes.formato import estado_global
from taludes.motor.metodos import Aviso


def _cond(*lista):
    return SimpleNamespace(avisos=tuple(lista), critico=lambda m: None)


def _res(est, pse, textos=()):
    return SimpleNamespace(condicion_de=lambda n: pse if n == "pseudoestatico" else est, avisos=tuple(textos),
                           modo="busqueda")


def test_el_mismo_aviso_en_las_dos_condiciones_sale_una_vez():
    a = Aviso("agua_sobre_terreno", "El nivel freático queda sobre el terreno.")
    r = _res(_cond(a), _cond(a), ["Estática: " + a.mensaje, "Pseudo-estática: " + a.mensaje])
    lista = avisos.avisos_mostrados(r)
    assert len(lista) == 1
    assert lista[0].nivel == "info" and lista[0].etiqueta == "(estática y pseudo-estática)"
    assert lista[0].linea == "El nivel freático queda sobre el terreno (estática y pseudo-estática)."


def test_aviso_distinto_o_de_una_sola_condicion_conserva_su_etiqueta():
    a = Aviso("agua_sobre_terreno", "Agua sobre el terreno.")
    b = Aviso("critico_en_borde", f"El círculo crítico de Bishop está en el borde de la grilla (derecho): "
                                  f"{avisos.SUGERENCIA_BORDE}")
    r = _res(_cond(a, b), _cond(a))
    lista = avisos.avisos_mostrados(r)
    assert [x.codigo for x in lista] == ["agua_sobre_terreno", "critico_en_borde"]
    assert lista[1].etiqueta == "(estática)" and lista[1].nivel == "aviso" and lista[1].ampliable
    assert "conviene ampliar" not in lista[1].texto            # la sugerencia no se repite en cada línea
    assert lista[0].etiqueta == "(estática y pseudo-estática)"


def test_avisos_de_la_capa_de_calculo_con_el_nombre_de_la_condicion():
    r = _res(_cond(), _cond(), ["El cálculo se canceló: los resultados están incompletos.",
                                "Estática: el círculo definido no es válido (x).",
                                "Pseudo-estática, Bishop: sin mecanismo de falla (FS mayor que 100)."])
    lista = avisos.avisos_mostrados(r)
    assert [x.nivel for x in lista] == ["aviso"] * 3
    assert lista[1].condiciones == ("estatico",) and lista[1].texto.startswith("el círculo definido")
    assert lista[2].condiciones == ("pseudoestatico",) and lista[2].texto.startswith("Bishop: sin mecanismo")


def test_resultado_real_sin_lineas_repetidas():
    r = resultado_de()
    lista = avisos.avisos_mostrados(r)
    lineas = [a.linea for a in lista]
    assert len(lineas) == len(set(lineas))
    assert any(a.ampliable for a in lista)
    assert not any(avisos.SUGERENCIA_BORDE in a.linea for a in lista)


def test_estado_global():
    assert estado_global(["cumple", "cumple"]) == "cumple"
    assert estado_global(["cumple", "no cumple"]) == "no cumple"
    assert estado_global(["no cumple", "inestable"]) == "inestable"
    assert estado_global(["cumple", "sin resultado"]) == "sin resultado"
    assert estado_global(["sin resultado", "sin resultado"]) == "sin resultado"
    assert estado_global([]) == "sin resultado"


GRILLA = {"x_min": 10.0, "x_max": 30.0, "y_min": 20.0, "y_max": 30.0, "nx": 5, "ny": 5}
TANG = {"y_min": -4.0, "y_max": 6.0, "pasos": 4}


@pytest.mark.parametrize("lado,campo,esperado", [("izquierdo", "x_min", 4.0), ("derecho", "x_max", 36.0),
                                                 ("superior", "y_max", 33.0), ("inferior", "y_min", 17.0)])
def test_la_grilla_crece_30_por_ciento_del_lado_alcanzado(lado, campo, esperado):
    g, t = avisos.ampliar(GRILLA, TANG, [lado])
    assert g[campo] == pytest.approx(esperado)
    for k in ("x_min", "x_max", "y_min", "y_max"):
        if k != campo:
            assert g[k] == GRILLA[k]
    assert t == TANG and (g["nx"], g["ny"]) == (5, 5)


@pytest.mark.parametrize("lado,campo,esperado", [("tangencia más profunda", "y_min", -7.0),
                                                 ("tangencia más alta", "y_max", 9.0)])
def test_las_tangencias_crecen_30_por_ciento(lado, campo, esperado):
    g, t = avisos.ampliar(GRILLA, TANG, [lado])
    assert t[campo] == pytest.approx(esperado) and g == GRILLA


def test_ampliacion_desde_un_resultado_real_apunta_a_los_lados_alcanzados():
    r, p = resultado_de(), proyecto_de()
    a = avisos.ampliacion(r, p)
    assert a is not None and "derecho" in a["lados"]
    g0 = p.analisis["grilla"]
    assert a["grilla"]["x_max"] == pytest.approx(g0["x_max"] + 0.3 * (g0["x_max"] - g0["x_min"]))
    assert a["grilla"]["x_min"] == g0["x_min"]


def test_sin_borde_no_hay_ampliacion():
    r = resultado_de(modo="circulo")
    assert avisos.ampliacion(r, proyecto_de(modo="circulo")) is None
