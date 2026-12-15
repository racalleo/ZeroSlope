"""Métodos elegidos por el usuario: proyecto, archivos antiguos y cálculo (el veredicto usa solo los elegidos)."""

import json

import pytest
from casos_geometria import ACADS_1A, proyecto_desde_modelo
from casos_memoria import CIRCULO
from taludes import calculo, memoria
from taludes.motor.normas import verificar
from taludes.proyecto import Proyecto, proyecto_ejemplo, proyecto_nuevo


def _personalizada(p):
    p.poner_norma("Personalizada")
    p.poner_sismo_dato("kh", 0.0)
    p.poner_sismo_dato("fs_estatico", 1.5)
    p.poner_sismo_dato("fs_pseudo", 1.0)
    return p


def test_proyecto_nuevo_calcula_bishop_y_morgenstern_price():
    assert proyecto_nuevo().analisis["metodos"] == ["bishop", "mp"]
    assert proyecto_ejemplo().analisis["metodos"] == ["bishop", "mp"]


def test_archivo_antiguo_abre_con_fellenius_y_bishop(tmp_path):
    d = proyecto_ejemplo().a_dict()
    del d["analisis"]["metodos"]
    ruta = tmp_path / "viejo.talud"
    ruta.write_text(json.dumps(d), encoding="utf-8")
    assert Proyecto.abrir(str(ruta)).analisis["metodos"] == ["bishop", "fellenius"]


def test_guardar_y_abrir_conserva_los_metodos(tmp_path):
    p = proyecto_ejemplo()
    p.poner_analisis(metodos=["mp", "janbu", "spencer"])
    ruta = tmp_path / "n.talud"
    p.guardar(str(ruta))
    assert Proyecto.abrir(str(ruta)).analisis["metodos"] == ["janbu", "spencer", "mp"]


@pytest.mark.parametrize("metodos", [[], ["x"], ["bishop", "x"], "bishop", [1], None])
def test_metodos_invalidos_no_cambian_nada(metodos):
    p = proyecto_ejemplo()
    antes = p.a_dict()
    with pytest.raises(ValueError):
        p.poner_analisis(metodos=metodos)
    assert p.a_dict() == antes


def test_metodos_sin_repetir_y_en_orden_del_registro():
    p = proyecto_ejemplo()
    p.poner_analisis(metodos=["mp", "bishop", "mp"])
    assert p.analisis["metodos"] == ["bishop", "mp"]


def test_cambiar_metodos_invalida_el_resultado():
    from taludes.documento import Documento
    d = Documento(proyecto_ejemplo())
    d.poner_resultado(object())
    d.editar("Métodos", lambda p: p.poner_analisis(metodos=["janbu"]))
    assert d.resultado is None


@pytest.fixture(scope="module")
def resultado_circulo():
    p = _personalizada(proyecto_desde_modelo(ACADS_1A["modelo"]))
    p.poner_analisis(modo="circulo", circulo=CIRCULO | {"xc": 31.5, "yc": 48.6, "R": 23.5},
                     metodos=["fellenius", "spencer"])
    return calculo.ejecutar(p)


def test_calcula_y_verifica_solo_los_elegidos(resultado_circulo):
    r = resultado_circulo
    assert r.metodos == ("fellenius", "spencer")
    assert [c for c, _ in r.nombres_metodos] == ["fellenius", "spencer"]
    for cond in (r.estatico, r.pseudoestatico):
        assert set(cond.verificaciones) == {"fellenius", "spencer"}
        assert cond.critico("bishop") is None and cond.critico("mp") is None
        assert cond.critico("spencer").spencer.fs is not None and cond.critico("spencer").bishop is None
        assert cond.verificacion("spencer").fs == cond.critico("spencer").spencer.fs


def test_el_veredicto_usa_solo_los_metodos_elegidos(resultado_circulo):
    import dataclasses
    r = resultado_circulo

    def con(cond, fs_f, fs_s):
        return dataclasses.replace(cond, verificaciones={"fellenius": verificar(fs_f, cond.minimo),
                                                         "spencer": verificar(fs_s, cond.minimo)})
    bueno = dataclasses.replace(r, estatico=con(r.estatico, 2.0, 2.1), pseudoestatico=con(r.pseudoestatico, 2.0, 2.1))
    assert memoria.veredicto(bueno) == (True, [])
    malo = dataclasses.replace(bueno, estatico=con(bueno.estatico, 2.0, 1.2))
    ok, fallas = memoria.veredicto(malo)
    assert not ok and len(fallas) == 1 and "Spencer" in fallas[0] and "Bishop" not in fallas[0]


def test_los_avisos_solo_hablan_de_los_metodos_elegidos(resultado_circulo):
    for texto in resultado_circulo.avisos:
        assert "Bishop" not in texto and "Janbu" not in texto and "Morgenstern" not in texto


def test_fellenius_y_bishop_dan_lo_mismo_que_antes_de_elegir_mas_metodos():
    a = _personalizada(proyecto_desde_modelo(ACADS_1A["modelo"]))
    b = _personalizada(proyecto_desde_modelo(ACADS_1A["modelo"]))
    for p, ms in ((a, ["bishop", "fellenius"]), (b, ["bishop", "fellenius", "janbu", "spencer", "mp"])):
        p.poner_analisis(modo="circulo", circulo={"xc": 31.5, "yc": 48.6, "R": 23.5}, metodos=ms)
    ra, rb = calculo.ejecutar(a), calculo.ejecutar(b)
    for m in ("bishop", "fellenius"):
        assert ra.estatico.verificacion(m).fs == rb.estatico.verificacion(m).fs
