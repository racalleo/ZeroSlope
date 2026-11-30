import math
import pytest
from taludes.motor.normas import NORMAS, verificar

NEC = NORMAS["NEC"]

def test_caso_puce_zona_vi_suelo_d():
    c = NEC.coeficiente_sismico({"zona": "VI", "perfil": "D"}, "permanente")
    assert c.kh == pytest.approx(0.336)
    assert [p.valor for p in c.pasos][:3] == pytest.approx([0.50, 1.12, 0.56])
    assert all(p.cita is not None for p in c.pasos)

@pytest.mark.parametrize("zona, perfil, fa", [("I", "E", 1.8), ("III", "C", 1.25), ("V", "A", 0.9), ("II", "B", 1.0)])
def test_tabla_fa(zona, perfil, fa):
    z = {"I": 0.15, "II": 0.25, "III": 0.30, "V": 0.40}[zona]
    assert NEC.coeficiente_sismico({"zona": zona, "perfil": perfil}, "permanente").kh == pytest.approx(0.6 * z * fa)

def test_zona_vi_con_z_mayor():
    assert NEC.coeficiente_sismico({"zona": "VI", "z_vi": 0.60, "perfil": "D"}, "permanente").kh == pytest.approx(0.6 * 0.60 * 1.12)

def test_temporal_reduce_kh_y_cambia_fs():
    assert NEC.coeficiente_sismico({"zona": "VI", "perfil": "D"}, "temporal").kh == pytest.approx(0.168)
    m = NEC.fs_minimos("temporal")
    assert (m.estatico, m.pseudoestatico) == (1.30, 1.00)
    p = NEC.fs_minimos("permanente")
    assert (p.estatico, p.pseudoestatico) == (1.50, 1.05)

@pytest.mark.parametrize("datos", [{"zona": "VII", "perfil": "D"}, {"zona": "VI", "perfil": "F"},
                                   {"perfil": "D"}, {"zona": "VI", "z_vi": 0.4, "perfil": "D"}])
def test_datos_invalidos(datos):
    with pytest.raises(ValueError):
        NEC.coeficiente_sismico(datos, "permanente")

def test_perfil_f_mensaje():
    with pytest.raises(ValueError, match="estudio especial de respuesta de sitio"):
        NEC.coeficiente_sismico({"zona": "I", "perfil": "F"}, "permanente")

def test_condicion_invalida():
    with pytest.raises(ValueError, match="condición"):
        NEC.fs_minimos("eterna")

def test_verificar():
    v = verificar(1.6, 1.5)
    assert v.cumple and v.margen == pytest.approx(1.6 / 1.5 - 1)
    assert not verificar(1.4, 1.5).cumple
    n = verificar(None, 1.5)
    assert not n.cumple and n.margen is None


def test_verificar_con_tolerancia():
    v = verificar(0.35 + 0.7, 1.05)
    assert v.cumple is True and v.estado == "cumple"

@pytest.mark.parametrize("fs, estado, cumple", [(0.8, "inestable", False), (1.2, "no cumple", False),
                                                 (1.5, "cumple", True), (None, "sin resultado", False)])
def test_verificar_estado(fs, estado, cumple):
    v = verificar(fs, 1.5)
    assert (v.estado, v.cumple) == (estado, cumple)
    if fs is None:
        assert v.margen is None

@pytest.mark.parametrize("fs, minimo", [(1.5, 0.0), (1.5, -1.0), (1.5, math.nan), (1.5, math.inf),
                                        (0.0, 1.5), (-1.0, 1.5), (math.nan, 1.5), (math.inf, 1.5)])
def test_verificar_valida(fs, minimo):
    with pytest.raises(ValueError):
        verificar(fs, minimo)
