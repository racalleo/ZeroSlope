"""Fase 7, T3: secciones 1 a 4 de la memoria (texto LaTeX)."""

import re

import pytest

from casos_memoria import proyecto_de, resultado_de
from taludes import memoria
from taludes.formato import kh_texto

OPC = memoria.OpcionesMemoria()


def _todo(norma="NEC", **kw):
    p, r = proyecto_de(norma, **kw), resultado_de(norma, **kw)
    return p, r, [memoria.sec_general(p, r, OPC), memoria.sec_datos(p, r, {}), memoria.sec_sismo(p, r),
                  memoria.sec_analisis(p, r)]


@pytest.mark.parametrize("norma", ["NEC", "NSR-10", "CE.020", "Personalizada"])
def test_ningun_punto_medio_y_dolares_equilibrados(norma):
    _, _, secciones = _todo(norma)
    for s in secciones:
        assert " · " not in s and "·" not in s
        sin_escapes = s.replace(r"\$", "")
        assert sin_escapes.count("$") % 2 == 0, "dólares sin cerrar"


def test_nec_cita_de_la_tabla_de_kh_y_kh_con_tres_decimales():
    p, r, _ = _todo("NEC")
    s = memoria.sec_sismo(p, r)
    assert "Tabla 4, nota (*)" in s
    assert kh_texto(r.coeficiente.kh) in s and re.fullmatch(r"\d\.\d{3}", kh_texto(r.coeficiente.kh))
    assert "NEC-SE-DS 2015" in s and "Tabla 5" in s
    # un paso por cada fila del procedimiento
    for paso in r.coeficiente.pasos:
        assert memoria.tx(paso.descripcion) in s


def test_nec_datos_ingresados_sin_z_vi_si_la_zona_no_es_vi():
    p, r, _ = _todo("NEC")
    s = memoria.sec_sismo(p, r)
    assert "Zona sísmica" in s and "Perfil de suelo" in s and "zona VI" not in s.split("Procedimiento")[0]


def test_ce020_dice_que_kh_es_criterio_del_profesional():
    p, r, secciones = _todo("CE.020")
    g = memoria.sec_general(p, r, OPC)
    assert "criterio del ingeniero" in g and "no da una fórmula" in g and "475 años" in g
    assert "Dato del usuario" in memoria.sec_sismo(p, r) or "definido por el profesional" in secciones[2]


def test_personalizada_dice_que_kh_y_los_fs_los_definio_el_usuario():
    p, r, _ = _todo("Personalizada")
    g = memoria.sec_general(p, r, OPC)
    assert "los definió el usuario" in g
    assert "valor definido por el usuario" in memoria.sec_sismo(p, r)


def test_nsr10_muestra_el_material_con_su_texto_completo():
    p, r, _ = _todo("NSR-10")
    s = memoria.sec_sismo(p, r)
    assert "Tabla H.5.2-1" in s and "Suelos, enrocados" in s
    assert "a$_{\\mathrm{max}}$" in s            # subíndice real en las fórmulas


@pytest.mark.parametrize("norma", ["NEC", "NSR-10", "CE.020", "Personalizada"])
def test_criterios_siempre_presentes(norma):
    p, r, _ = _todo(norma)
    g = memoria.sec_general(p, r, OPC)
    assert "se toman de servicio" in g and "no reciben fuerza sísmica" in g           # cargas
    assert "Variante de Fellenius usada" in g and "b = \\Delta l\\cos\\alpha" in g     # variante y Bishop
    assert "agua\\_sobre\\_terreno" in g and "se recorta a la superficie" in g         # agua
    assert "cuerda del arco" in g                                                       # base de la dovela
    assert "k_v = 0" in g                                                               # sin componente vertical


def test_variante_hvorslev_y_kv_se_dicen():
    p, r = proyecto_de(variante="hvorslev", kv=0.05), resultado_de(variante="hvorslev", kv=0.05)
    g = memoria.sec_general(p, r, OPC)
    assert "de Hvorslev" in g and "\\cos^{2}\\alpha" in g
    assert "k_v = 0.050" in g and "reduce el peso" in g
    s = memoria.sec_sismo(p, r)
    assert "k_v = 0.050" in s and "no proviene de la norma" in s


def test_nivel_completo_trae_formulas_y_resumido_no():
    p, r = proyecto_de(), resultado_de()
    c = memoria.sec_general(p, r, memoria.OpcionesMemoria("completo"))
    assert r"\frac" in c and "m_\\alpha" in c and "Mohr-Coulomb" in c and "Kramer, 1996" in c
    res = memoria.sec_general(p, r, memoria.OpcionesMemoria("resumido"))
    assert r"\frac" not in res and "Mohr-Coulomb" not in res
    assert "se toman de servicio" in res                   # los criterios van en los dos niveles


def test_datos_con_cargas_listan_sus_tablas():
    p, r, _ = _todo(cargas=True)
    s = memoria.sec_datos(p, r, {})
    assert "Cargas puntuales" in s and "Cargas distribuidas" in s and "No se consideraron cargas" not in s
    assert "Contacto 1" in s and "Nivel freático" in s and "Relleno" in s and "Arcilla" in s
    assert "20.000" in s and "5.000" in s                  # P y q


def test_datos_sin_cargas_no_hay_tabla_vacia():
    p, r, _ = _todo(cargas=False)
    s = memoria.sec_datos(p, r, {})
    assert "No se consideraron cargas externas" in s
    assert "Cargas puntuales" not in s and "Cargas distribuidas" not in s


def test_datos_sin_nivel_freatico():
    p = proyecto_de()
    p.poner_freatico(None)
    s = memoria.sec_datos(p, resultado_de(), {})
    assert "No se definió nivel freático" in s


def test_datos_inserta_la_figura_del_modelo(tmp_path):
    png = tmp_path / "modelo.png"
    png.write_bytes(b"x")
    s = memoria.sec_datos(proyecto_de(), resultado_de(), {"modelo": str(png)})
    assert "includegraphics" in s and "modelo.png" in s


def test_analisis_busqueda_lista_grilla_y_conteos():
    p, r = proyecto_de(), resultado_de()
    s = memoria.sec_analisis(p, r)
    assert "Grilla de centros" in s and "Centros en total" in s and "16" in s
    assert str(r.estatico.busqueda.evaluados) in s and str(r.pseudoestatico.busqueda.validos) in s
    for motivo in r.estatico.busqueda.descartados:
        assert memoria.tx(motivo) in s
    assert "Refinamiento alrededor del crítico" in s and "Profundidad mínima" in s


def test_analisis_modo_circulo_no_tiene_grilla():
    p, r = proyecto_de(modo="circulo"), resultado_de(modo="circulo")
    s = memoria.sec_analisis(p, r)
    assert "Círculo definido" in s and "Grilla de centros" not in s and "Círculos evaluados" not in s
    assert "18.000" in s


def test_analisis_grilla_propuesta_se_avisa():
    p = proyecto_de()
    p.poner_analisis(grilla=None, tangencias=None)
    s = memoria.sec_analisis(p, resultado_de())
    assert "propuestos automáticamente" in s
