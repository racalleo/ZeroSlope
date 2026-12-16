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


def test_metodos_elegidos_solo_se_calculan_esos():
    from casos_geometria import ACADS_1C
    from taludes.motor import Circulo, analizar_circulo
    c = Circulo(34.5, 42.57, 18.25)
    a = analizar_circulo(ACADS_1C["modelo"], c, metodos=("mp", "janbu"))
    assert a.bishop is None and a.fellenius is None and a.spencer is None
    assert a.mp.fs is not None and a.janbu.fs is not None
    assert a.resultado("mp") is a.mp and a.resultado("bishop") is None
    por_defecto = analizar_circulo(ACADS_1C["modelo"], c)
    assert por_defecto.fellenius.fs is not None and por_defecto.bishop.fs is not None and por_defecto.mp is None
    assert por_defecto.bishop.fs == analizar_circulo(ACADS_1C["modelo"], c, metodos=("bishop",)).bishop.fs


def test_metodos_invalidos():
    import pytest
    from casos_geometria import ACADS_1C
    from taludes.motor import Circulo, analizar_circulo
    with pytest.raises(ValueError):
        analizar_circulo(ACADS_1C["modelo"], Circulo(34.5, 42.57, 18.25), metodos=())
    with pytest.raises(ValueError):
        analizar_circulo(ACADS_1C["modelo"], Circulo(34.5, 42.57, 18.25), metodos=("bishop", "x"))
