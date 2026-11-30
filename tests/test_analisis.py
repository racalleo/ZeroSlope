import pytest
from casos_geometria import ACADS_1A, ACADS_1D
from taludes.motor import Circulo, analizar_circulo

def test_circulo_valido_da_los_dos_metodos():
    a = analizar_circulo(ACADS_1A["modelo"], Circulo(30.0, 45.0, 21.0))
    assert a.discretizacion.valida
    assert a.fellenius.fs > 0 and a.bishop.fs > 0
    assert a.fellenius.metodo == "Fellenius (clásica)"

def test_circulo_invalido_no_da_fs():
    a = analizar_circulo(ACADS_1A["modelo"], Circulo(30.0, 100.0, 5.0))
    assert not a.discretizacion.valida
    assert a.fellenius is None and a.bishop is None

def test_sismo_baja_el_fs():
    estatico = analizar_circulo(ACADS_1D["modelo"], Circulo(38.0, 45.0, 21.0)).bishop.fs
    sismico = analizar_circulo(ACADS_1D["modelo"], Circulo(38.0, 45.0, 21.0), kh=0.15).bishop.fs
    assert sismico < estatico
