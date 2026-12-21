"""Fase 7, T4: secciones 5 y 6, anexos, documento() y generar() sin compilar."""

import dataclasses
import os
import re

import pytest

from casos_memoria import proyecto_de, resultado_de
from taludes import memoria
from taludes.calculo import CONDICIONES, METODOS
from taludes.formato import fs_texto, num
from taludes.motor.normas import verificar


def _figuras(tmp_path, busqueda=True):
    figs = {"modelo": str(tmp_path / "modelo.png")}
    for c, _ in CONDICIONES:
        for m, _ in METODOS:
            figs[f"critico_{c}_{m}"] = str(tmp_path / f"critico_{c}_{m}.png")
            if busqueda:
                figs[f"mapa_{c}_{m}"] = str(tmp_path / f"mapa_{c}_{m}.png")
    for ruta in figs.values():
        open(ruta, "wb").write(b"png")
    return figs


def test_resultados_por_condicion_y_metodo_con_los_fs_mostrados():
    p, r = proyecto_de(), resultado_de()
    s = memoria.sec_resultados(p, r, {}, memoria.OpcionesMemoria())
    assert "Condición estática" in s and "Condición pseudo-estática" in s
    for c, _ in CONDICIONES:
        cond = r.condicion_de(c)
        for m, nombre in cond.nombres_metodos:
            v = cond.verificacion(m)
            assert memoria.tx(fs_texto(v.fs)) in s and nombre in s
            crit = cond.critico(m)
            assert num(crit.circulo.R, 3) in s


def test_estados_con_cumple_nocumple_inestable():
    p, r = proyecto_de(), resultado_de()
    s = memoria.sec_resultados(p, r, {}, memoria.OpcionesMemoria())
    assert r"\nocumple{}" in s and r"\inestable{}" in s            # el ejemplo no cumple y es inestable en sismo
    assert r"\cumple{}" not in s


def _que_cumple(r):
    def cond(c):
        return dataclasses.replace(c, verificaciones={"bishop": verificar(2.1, c.minimo),
                                                         "fellenius": verificar(2.0, c.minimo)})
    return dataclasses.replace(r, estatico=cond(r.estatico), pseudoestatico=cond(r.pseudoestatico))


def test_resumen_cumple_y_no_cumple():
    p, r = proyecto_de(), resultado_de()
    malo = memoria.sec_resumen(p, r)
    assert "NO CUMPLE" in malo and "fcolorbox{black}{white}" in malo and malo.count(r"\item") == 4
    bueno = memoria.sec_resumen(p, _que_cumple(r))
    assert "CUMPLE" in bueno and "NO CUMPLE" not in bueno and r"\cumple{}" in bueno
    assert r"\colorbox{negroestado}" in bueno and "verde" not in bueno


def test_resumen_observaciones_y_firmas():
    p, r = proyecto_de(), resultado_de()
    p.datos["notas"] = "Primera línea\nSegunda línea con 50 % y _guion_"
    s = memoria.sec_resumen(p, r)
    assert r"\subsection{Observaciones}" in s and "Primera línea" in s and r"50 \%" in s and r"\_guion\_" in s
    assert "Elaborado por" not in s                                # las firmas están en la portada
    p.datos["notas"] = ""
    assert "Observaciones" not in memoria.sec_resumen(p, r)


def test_una_sola_seccion_de_observaciones_sin_texto_repetido():
    p, r = proyecto_de(), resultado_de()
    p.datos["notas"] = "Revisar drenaje"
    p.memoria["observaciones"] = "Revisar drenaje\nTaludes de corte con bermas"
    s = memoria.sec_resumen(p, r)
    assert s.count("Observaciones") == 1 and "del calculista" not in s and "del profesional" not in s
    assert s.count("Revisar drenaje") == 1 and "Taludes de corte con bermas" in s
    p.datos["notas"] = ""
    s = memoria.sec_resumen(p, r)
    assert s.count(r"\subsection{Observaciones}") == 1 and "Revisar drenaje" in s


def _filas_de_dovelas(s):
    """Filas de datos de la longtable: empiezan con el número de dovela."""
    return [ln for ln in s.splitlines() if re.match(r"^\d+ & ", ln)]


def test_tabla_de_dovelas_completa_va_al_anexo_con_n_filas_y_totales():
    p, r = proyecto_de(), resultado_de()
    sec5 = memoria.sec_resultados(p, r, {}, memoria.OpcionesMemoria("completo"))
    assert _filas_de_dovelas(sec5) == [] and "Totales de las" in sec5       # en la sección 5 solo los totales
    s = memoria.anexo_dovelas(p, r)
    n_total = sum(len(r.condicion_de(c).critico(m).discretizacion.dovelas)
                  for c, _ in CONDICIONES for m in r.metodos)       # una tabla por método y por condición
    assert len(_filas_de_dovelas(s)) == n_total
    n_tablas = 2 * len(r.metodos)
    assert s.count(r"\rowcolor{grisclaro}") == n_tablas             # una fila de totales por tabla
    assert r"\scriptsize" in s and s.count(r"\begin{longtable}") == n_tablas
    res = r.estatico.critico("bishop").bishop
    assert num(res.suma_resistente, 3) in s


def test_tabla_de_dovelas_resumida_solo_totales():
    p, r = proyecto_de(), resultado_de()
    s = memoria.sec_resultados(p, r, {}, memoria.OpcionesMemoria("resumido"))
    assert _filas_de_dovelas(s) == [] and "Totales de las" in s and r"\begin{longtable}" not in s
    assert r"\dfrac" not in s                                     # sin sustituciones en el nivel resumido


def test_sin_dovelas_si_se_desactiva():
    p, r = proyecto_de(), resultado_de()
    s = memoria.sec_resultados(p, r, {}, memoria.OpcionesMemoria(incluir_dovelas=False))
    assert "Dovelas del círculo" not in s and "Totales de las" not in s


def test_avisos_del_calculo_se_listan():
    p, r = proyecto_de(), resultado_de()
    s = memoria.sec_resultados(p, r, {}, memoria.OpcionesMemoria())
    assert "Avisos del cálculo" in s
    for texto in r.avisos:
        assert memoria.tx(texto) in s
    sin = dataclasses.replace(r, avisos=())
    assert "no produjo avisos" in memoria.sec_resultados(p, sin, {}, memoria.OpcionesMemoria())


def test_figuras_se_insertan_y_el_mapa_depende_de_la_opcion(tmp_path):
    p, r = proyecto_de(), resultado_de()
    figs = _figuras(tmp_path)
    con = memoria.sec_resultados(p, r, figs, memoria.OpcionesMemoria())
    assert con.count("critico_") == 4 and con.count("mapa_") == 4
    sin = memoria.sec_resultados(p, r, figs, memoria.OpcionesMemoria(incluir_mapa=False))
    assert sin.count("critico_") == 4 and "mapa_" not in sin


def test_modo_circulo_no_lleva_mapas(tmp_path):
    p, r = proyecto_de(modo="circulo"), resultado_de(modo="circulo")
    s = memoria.sec_resultados(p, r, _figuras(tmp_path, busqueda=True), memoria.OpcionesMemoria())
    assert "mapa_" not in s and "Círculo definido" in s


def test_anexos_solo_referencias_conocidas_y_las_de_la_norma():
    p, r = proyecto_de(), resultado_de()
    s = memoria.anexos(p, r)
    assert r"\appendix" in s and "Notación" in s and "Referencias" in s
    assert "Fellenius (1927)" in s and "Bishop (1955)" in s and "Kramer (1996)" in s and "WJARR" in s
    assert "NEC-SE-GC 2015, Tabla 4, nota (*)" in s
    assert "NSR" not in s and "CE.020" not in s
    n, rn = proyecto_de("NSR-10"), resultado_de("NSR-10")
    assert "NSR-10 Título H, Tabla H.5.2-1" in memoria.anexos(n, rn)


def test_documento_arma_todo_en_orden(tmp_path):
    p, r = proyecto_de(), resultado_de()
    tex = memoria.documento(p, r, _figuras(tmp_path))
    orden = [r"\begin{document}", r"\begin{titlepage}", r"\tableofcontents", r"\section{Información general}",
             r"\section{Datos de diseño}", r"\section{Sismo y criterios de la norma}", r"\section{Análisis}",
             r"\section{Resultados}", r"\section{Resumen y conclusiones}", r"\appendix", r"\end{document}"]
    posiciones = [tex.index(x) for x in orden]
    assert posiciones == sorted(posiciones)
    assert " · " not in tex and "·" not in tex
    assert "\n\n\n" not in tex


def test_documento_respeta_las_opciones(tmp_path):
    p, r = proyecto_de(), resultado_de()
    figs = _figuras(tmp_path)
    completo = memoria.documento(p, r, figs, memoria.OpcionesMemoria("completo"))
    resumido = memoria.documento(p, r, figs, memoria.OpcionesMemoria("resumido", incluir_mapa=False))
    assert len(resumido) < len(completo)
    assert r"\frac" in completo and r"\frac" not in resumido and "mapa_" not in resumido


def test_documento_rechaza_un_resultado_cancelado():
    p, r = proyecto_de(), resultado_de()
    with pytest.raises(ValueError, match="canceló"):
        memoria.documento(p, dataclasses.replace(r, cancelado=True))


def test_documento_todas_las_normas_y_modos():
    for norma in ("NEC", "NSR-10", "CE.020", "Personalizada"):
        for modo in ("busqueda", "circulo"):
            tex = memoria.documento(proyecto_de(norma, modo), resultado_de(norma, modo))
            assert r"\end{document}" in tex and norma in tex


def test_generar_sin_compilar_escribe_tex_logo_y_figuras(tmp_path):
    p, r = proyecto_de(), resultado_de()
    (tmp_path / "ori").mkdir()
    figs = _figuras(tmp_path / "ori")
    destino = tmp_path / "salida" / "Memoria_Prueba.pdf"
    destino.parent.mkdir()
    res = memoria.generar(p, r, str(destino), figs, compilar=False)
    carpeta = destino.parent / "Memoria_Prueba_archivos"
    assert res.pdf is None and res.tex == str(carpeta / "Memoria_Prueba.tex")
    assert os.path.exists(res.tex) and not (carpeta / "zeroslope_mono_negro.png").exists()
    assert (carpeta / "modelo.png").exists() and (carpeta / "critico_estatico_bishop.png").exists()
    assert not destino.exists()
    texto = open(res.tex, encoding="utf-8").read()
    assert "MEMORIA DE CÁLCULO" in texto and "modelo.png" in texto
    assert res.cumple is False and len(res.fallas) == 4


def test_compilar_sin_tectonic_da_un_error_en_espanol(tmp_path, monkeypatch):
    monkeypatch.setattr(memoria, "buscar_tectonic", lambda: None)
    tex = tmp_path / "a.tex"
    tex.write_text("x")
    with pytest.raises(FileNotFoundError, match="Tectonic"):
        memoria.compilar_tex(str(tex))


def test_documento_sobrio_sin_verde_ni_marca_ajena():
    p, r = proyecto_de(), resultado_de()
    t = memoria.documento(p, r, {}, memoria.OpcionesMemoria())
    for prohibido in ("08FE75", "05B957", "logo_cota_cero", "{verde}", "COTA CERO", "zeroslope_mono"):
        assert prohibido not in t
    assert r"\cumple{}" in t or r"\nocumple{}" in t
