"""Capa de cálculo: Proyecto -> ResultadoCalculo (estático y pseudo-estático, verificación normativa)."""

from dataclasses import asdict, replace

import pytest

from casos_geometria import ACADS_1A, ACADS_1D, proyecto_desde_modelo
from taludes import calculo
from taludes.formato import fs_texto
from taludes.motor import grilla_propuesta
from taludes.motor.normas import NORMAS
from taludes.proyecto import Proyecto, proyecto_ejemplo, proyecto_nuevo


def _personalizada(p, kh, fs_est=1.5, fs_pse=1.0):
    p.poner_norma("Personalizada")
    p.poner_sismo_dato("kh", kh)
    p.poner_sismo_dato("fs_estatico", fs_est)
    p.poner_sismo_dato("fs_pseudo", fs_pse)
    return p


def _cerca(valor, esperado, tol=0.03):
    assert valor == pytest.approx(esperado, rel=tol)


@pytest.fixture(scope="module")
def res_1a():
    p = _personalizada(proyecto_desde_modelo(ACADS_1A["modelo"]), 0.0)
    return calculo.ejecutar(p)


def test_acads_1a_estatico_contra_slide2(res_1a):
    r = res_1a
    assert not r.cancelado
    _cerca(r.estatico.critico_bishop.bishop.fs, ACADS_1A["slide2_bishop"])
    v = r.estatico.verificacion_bishop
    # FS < 1: `verificar` lo clasifica como "inestable" (ruling: el plan decía "no cumple")
    assert v.estado == "inestable" and not v.cumple
    assert r.estatico.minimo == 1.5 and r.pseudoestatico.minimo == 1.0
    assert r.coeficiente.kh == 0.0
    # con kh = 0 la pseudo-estática coincide con la estática
    _cerca(r.pseudoestatico.critico_bishop.bishop.fs, r.estatico.critico_bishop.bishop.fs, 1e-6)
    assert r.estatico.busqueda is not None and r.estatico.analisis is None


def test_acads_1d_pseudoestatico_contra_slide2():
    p = _personalizada(proyecto_desde_modelo(ACADS_1D["modelo"]), 0.15, fs_est=1.3, fs_pse=1.0)
    r = calculo.ejecutar(p)
    _cerca(r.pseudoestatico.critico_bishop.bishop.fs, ACADS_1D["slide2_bishop"])
    assert r.pseudoestatico.kh == 0.15 and r.estatico.kh == 0.0
    assert r.estatico.critico_bishop.bishop.fs > r.pseudoestatico.critico_bishop.bishop.fs


def test_modo_circulo_definido(res_1a):
    c = res_1a.estatico.critico_bishop.circulo
    p = _personalizada(proyecto_desde_modelo(ACADS_1A["modelo"]), 0.0)
    p.poner_analisis(modo="circulo", circulo={"xc": c.xc, "yc": c.yc, "R": c.R})
    r = calculo.ejecutar(p)
    assert r.estatico.analisis is not None and r.estatico.busqueda is None
    assert r.estatico.critico_bishop is r.estatico.analisis
    _cerca(r.estatico.critico_bishop.bishop.fs, res_1a.estatico.critico_bishop.bishop.fs, 1e-9)
    assert r.modo == "circulo"


def test_modo_circulo_sin_circulo_lanza():
    p = _personalizada(proyecto_desde_modelo(ACADS_1A["modelo"]), 0.0)
    p.poner_analisis(modo="circulo")
    with pytest.raises(ValueError, match="en el modo Análisis"):
        calculo.configurar(p)


def test_modo_circulo_invalido_da_aviso_y_sin_resultado():
    p = _personalizada(proyecto_desde_modelo(ACADS_1A["modelo"]), 0.0)
    p.poner_analisis(modo="circulo", circulo={"xc": 500.0, "yc": 500.0, "R": 1.0})
    r = calculo.ejecutar(p)
    assert r.estatico.verificacion_bishop.estado == "sin resultado"
    assert any("no es válido" in a for a in r.avisos)


def test_nec_kh_es_06_z_fa():
    p = proyecto_ejemplo()                                     # NEC permanente
    p.poner_sismo_dato("zona", "IV")
    p.poner_sismo_dato("perfil", "D")
    cfg = calculo.configurar(p)
    assert cfg.coeficiente.kh == pytest.approx(0.6 * 0.35 * 1.25)
    assert cfg.minimos.estatico == 1.5 and cfg.minimos.pseudoestatico == 1.05


def test_nec_con_datos_vacios_usa_los_defectos_de_la_norma():
    cfg = calculo.configurar(proyecto_ejemplo())               # zona VI, Z = 0.50, perfil D
    assert cfg.coeficiente.kh == pytest.approx(0.6 * 0.5 * 1.12)


def test_textos_numericos_se_convierten_antes_de_la_norma():
    p = proyecto_ejemplo()
    p.poner_sismo_dato("zona", "VI")
    p.sismo["datos"]["z_vi"] = "0,6"                           # archivo editado a mano: texto con coma
    assert calculo.configurar(p).coeficiente.kh == pytest.approx(0.6 * 0.6 * 1.12)
    p.sismo["datos"]["z_vi"] = "abc"
    with pytest.raises(ValueError, match="abc"):
        calculo.configurar(p)


def test_personalizada_sin_datos_lanza_valueerror():
    p = proyecto_ejemplo()
    p.poner_norma("Personalizada")
    with pytest.raises(ValueError, match="kh"):
        calculo.configurar(p)


def test_proyecto_invalido_lanza_con_el_mensaje():
    p = proyecto_ejemplo()
    p.asignacion = [0]                                         # faltan materiales de estratos
    mensaje = p.problemas()[0]
    with pytest.raises(ValueError) as e:
        calculo.configurar(p)
    assert mensaje in str(e.value)


def test_terreno_plano_no_lanza_y_cumple():
    p = _personalizada(proyecto_nuevo(), 0.1, fs_est=1.5, fs_pse=1.0)
    g, t = grilla_propuesta(p.a_modelo())
    p.poner_analisis(grilla=asdict(replace(g, nx=4, ny=4)), tangencias=asdict(replace(t, pasos=4)), refinar=False)
    r = calculo.ejecutar(p)                      # con kh > 0 el FS pseudo-estático es finito: solo no debe lanzar
    assert r.pseudoestatico.verificacion_bishop.estado in ("cumple", "no cumple", "inestable", "sin resultado")
    for cond in (r.estatico,):
        for metodo in r.metodos:
            v = cond.verificacion(metodo)
            fs = v.fs
            if fs is None:
                assert fs_texto(fs) == "sin resultado"
            elif fs >= 100:
                assert fs_texto(fs) == "> 100 (sin mecanismo de falla)" and v.cumple
            else:
                pytest.fail(f"un terreno plano no debe dar FS = {fs}")


def test_cancelacion_devuelve_lo_calculado():
    p = _personalizada(proyecto_desde_modelo(ACADS_1A["modelo"]), 0.0)
    llamadas = []

    def progreso(f):
        llamadas.append(f)
        return f < 0.2

    r = calculo.ejecutar(p, progreso)
    assert r.cancelado is True
    assert any("canceló" in a for a in r.avisos)
    assert r.pseudoestatico.busqueda is None
    assert r.pseudoestatico.verificacion_bishop.estado == "sin resultado"
    assert max(llamadas) < 0.5 and all(b >= a for a, b in zip(llamadas, llamadas[1:]))


def test_progreso_llega_a_uno_sin_cancelar():
    p = _personalizada(proyecto_desde_modelo(ACADS_1A["modelo"]), 0.1)
    p.poner_analisis(grilla={"x_min": 20, "x_max": 50, "y_min": 36, "y_max": 50, "nx": 3, "ny": 3},
                     tangencias={"y_min": 20.5, "y_max": 30, "pasos": 3}, refinar=False)
    llamadas = []
    r = calculo.ejecutar(p, lambda f: llamadas.append(f) or True)
    assert not r.cancelado
    assert llamadas[-1] == pytest.approx(1.0) and any(f == pytest.approx(0.5) for f in llamadas)


def test_grilla_explicita_se_usa():
    p = _personalizada(proyecto_desde_modelo(ACADS_1A["modelo"]), 0.0)
    p.poner_analisis(grilla={"x_min": 20, "x_max": 50, "y_min": 36, "y_max": 50, "nx": 3, "ny": 3},
                     tangencias={"y_min": 20.5, "y_max": 30, "pasos": 3}, refinar=False)
    r = calculo.ejecutar(p)
    assert len(r.estatico.busqueda.mapa) == 9


def test_cada_condicion_tiene_su_propia_busqueda(res_1a):
    assert res_1a.estatico.busqueda is not res_1a.pseudoestatico.busqueda


def test_normas_conocidas_tienen_campos():
    assert set(NORMAS) == {"NEC", "NSR-10", "CE.020", "Personalizada"}
    assert isinstance(Proyecto(), Proyecto)
