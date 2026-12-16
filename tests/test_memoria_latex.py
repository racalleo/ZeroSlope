"""Fase 7, T2: núcleo de la memoria (texto a LaTeX, números, tablas, portada, preámbulo, Tectonic)."""

import dataclasses
import os
from pathlib import Path

import pytest

from casos_memoria import proyecto_de, resultado_de
from taludes import memoria, rutas
from taludes.motor.normas import verificar


def test_tx_escapa_los_caracteres_especiales():
    t = memoria.tx(r"a & b % c $ d # e _ f { g } h ~ i ^ j \ k")
    for esperado in (r"\&", r"\%", r"\$", r"\#", r"\_", r"\{", r"\}", r"\textasciitilde{}",
                     r"\textasciicircum{}", r"\textbackslash{}"):
        assert esperado in t
    assert "$ d" not in t.replace(r"\$", "")        # ningún dólar sin escapar


def test_tx_simbolos_a_modo_matematico():
    assert memoria.tx("φ'") == r"$\phi$'"
    assert memoria.tx("γ·W") == r"$\gamma\cdot$W"
    assert memoria.tx("Σ Δl") == r"$\Sigma$ $\Delta$l"
    assert memoria.tx("30°") == r"30$^{\circ}$"
    assert memoria.tx("tonf/m²") == r"tonf/m$^{2}$"
    assert memoria.tx("FS ≥ 1.5 y ≤ 2") == r"FS $\geq$ 1.5 y $\leq$ 2"
    assert memoria.tx("α") == r"$\alpha$"


def test_tx_guion_bajo_se_escapa_y_sub_hace_subindice():
    assert memoria.tx("γ_nat") == r"$\gamma$\_nat"
    assert memoria.sub("γ_nat") == r"$\gamma_{\mathrm{nat}}$"
    assert memoria.sub("a_max y K_ST") == r"a$_{\mathrm{max}}$ y K$_{\mathrm{ST}}$"
    assert memoria.sub("sin subindice") == memoria.tx("sin subindice")


def test_tx_no_deja_dolares_pegados_ni_punto_medio_de_separador():
    t = memoria.tx("$φ")
    assert t == r"\$$\phi$"
    assert " · " not in memoria.tx("a · b").replace(r"$\cdot$", "")


def test_num_usa_punto_decimal():
    assert memoria.num(1.23456, 3) == "1.235"
    assert memoria.num(2.0, 2) == "2.00"
    assert memoria.num(None) == "-"


def test_tabla_y_figura(tmp_path):
    t = memoria.tabla([("A", "l"), ("B", "r")], [["x", "1"], ["y", "2"]], "Titulo", "pie de tabla")
    assert r"\begin{table}[H]" in t and r"\caption{Titulo}" in t and r"\toprule" in t and "pie de tabla" in t
    assert t.count(r" \\") == 3                                   # encabezado y dos filas
    assert memoria.figura(None, "f") == "" and memoria.figura(str(tmp_path / "no.png"), "f") == ""
    png = tmp_path / "fig.png"
    png.write_bytes(b"x")
    assert r"\includegraphics[width=\linewidth]{fig.png}" in memoria.figura(str(png), "Mi figura")


def test_tabla_larga_repite_encabezado_y_pone_totales():
    t = memoria.tabla_larga([("n", "c"), ("v", "r")], [["1", "2"], ["2", "3"]], "Dovelas", totales=["Σ", "5"])
    assert r"\begin{longtable}" in t and r"\endhead" in t and r"\endfirsthead" in t
    assert t.index("2 & 3") < t.index("Σ & 5")


def test_opciones_validan_el_nivel():
    assert memoria.OpcionesMemoria().completo
    assert not memoria.OpcionesMemoria(nivel="resumido").completo
    with pytest.raises(ValueError):
        memoria.OpcionesMemoria(nivel="otro")


def test_portada_tiene_el_proyecto_y_ningun_punto_medio():
    p, r = proyecto_de(), resultado_de()
    t = memoria.portada(p, r, memoria.titulo_documento(p))
    assert "Talud de ejemplo" in t and "MEMORIA DE CÁLCULO" in t and "Ing. Revisor" in t and "REG-123" in t
    assert memoria.titulo_documento(p).endswith("Nº MC-001")
    assert " · " not in t and "·" not in t
    assert "NEC" in t and "permanente" in t


def test_portada_con_resultado_que_no_cumple_lleva_el_banner():
    p, r = proyecto_de(), resultado_de()
    ok, fallas = memoria.veredicto(r)
    assert not ok and fallas
    t = memoria.portada(p, r, "Memoria de cálculo")
    assert "NO CUMPLE" in t and r"\colorbox{rojo}" in t and f"{len(fallas)} observación" in t


def _que_cumple(r):
    """El mismo resultado con todas las verificaciones en verde (construido a mano con las dataclasses)."""
    def cond(c):
        return dataclasses.replace(c, verificaciones={"bishop": verificar(2.1, c.minimo),
                                                         "fellenius": verificar(2.0, c.minimo)})
    return dataclasses.replace(r, estatico=cond(r.estatico), pseudoestatico=cond(r.pseudoestatico))


def test_portada_que_cumple_no_lleva_banner():
    p = proyecto_de()
    r = _que_cumple(resultado_de())
    assert memoria.veredicto(r) == (True, [])
    t = memoria.portada(p, r, "Memoria de cálculo")
    assert "ATENCIÓN" not in t and r"\colorbox{rojo}" not in t


def test_veredicto_un_metodo_sin_resultado_no_cumple():
    r = _que_cumple(resultado_de())
    sin = dataclasses.replace(r.estatico, verificaciones={**r.estatico.verificaciones,
                                                           "bishop": verificar(None, 1.5)})
    ok, fallas = memoria.veredicto(dataclasses.replace(r, estatico=sin))
    assert not ok and len(fallas) == 1 and "sin resultado" in fallas[0]


def test_portada_datos_vacios_no_falla():
    p = proyecto_de()
    for k in list(p.datos):
        p.datos[k] = ""
    t = memoria.portada(p, resultado_de(), memoria.titulo_documento(p))
    assert "MEMORIA DE CÁLCULO" in t and memoria.titulo_documento(p) == "Memoria de cálculo"


def test_preambulo_tiene_comandos_y_no_lleva_marca_ajena():
    p = proyecto_de()
    t = memoria.preambulo(p, memoria.titulo_documento(p))
    for comando in (r"\newcommand{\cumple}", r"\newcommand{\nocumple}", r"\newcommand{\ok}", r"\newcommand{\mal}",
                    r"\newcommand{\aviso}", r"\newenvironment{calculo}"):
        assert comando in t
    for prohibido in ("08FE75", "05B957", "logo_cota_cero", "{verde}", "verdeosc", "COTA CERO", "zeroslope_mono"):
        assert prohibido not in t
    assert r"Página \thepage\ de \pageref*{LastPage}" in t
    assert " · " not in t


def test_buscar_tectonic_respeta_la_variable_de_entorno(tmp_path, monkeypatch):
    falso = tmp_path / "tectonic.exe"
    falso.write_text("x")
    monkeypatch.setenv("TECTONIC", str(falso))
    assert memoria.buscar_tectonic() == str(falso)
    monkeypatch.setenv("TECTONIC", str(tmp_path / "no_existe.exe"))
    assert memoria.buscar_tectonic() != str(tmp_path / "no_existe.exe")


def test_opciones_y_entorno_de_tectonic_en_desarrollo():
    assert memoria.opciones_tectonic() == []
    assert isinstance(memoria.entorno_tectonic(), dict)


def test_entorno_tectonic_empaquetado_copia_la_cache(tmp_path, monkeypatch):
    cache = tmp_path / "cache"
    cache.mkdir()
    (cache / "dato.txt").write_text("1")
    monkeypatch.setattr(memoria, "CACHE_INCLUIDA", cache)
    monkeypatch.setattr(rutas, "empaquetado", lambda: True)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    env = memoria.entorno_tectonic()
    destino = Path(env["TECTONIC_CACHE_DIR"])
    assert (destino / "dato.txt").exists() and destino.parent.name == "ZeroSlope"
    assert memoria.opciones_tectonic() == ["-C"]
