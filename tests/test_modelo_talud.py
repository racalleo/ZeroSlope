import pytest
from taludes.motor import Material, Modelo
from taludes.motor.geometria import Polilinea

SUELO = Material("arcilla", 1.8, 1.9, 2.0, 25.0)
SUP = Polilinea(((0, 10), (10, 10), (20, 20), (40, 20)))

def test_contacto_sobre_el_terreno_se_recorta():
    m = Modelo(SUP, (SUELO, SUELO), y_fondo=0, contactos=(Polilinea(((0, 15), (40, 15))),))
    assert m.contacto_recortado(0, 5) == 10       # sobre el terreno: coincide con la superficie
    assert m.contacto_recortado(0, 30) == 15

def test_numero_de_materiales():
    with pytest.raises(ValueError, match="materiales"):
        Modelo(SUP, (SUELO,), y_fondo=0, contactos=(Polilinea(((0, 5), (40, 5))),))

def test_contactos_que_se_cruzan():
    c1 = Polilinea(((0, 8), (40, 2)))
    c2 = Polilinea(((0, 3), (40, 7)))
    with pytest.raises(ValueError, match="contacto"):
        Modelo(SUP, (SUELO,) * 3, y_fondo=0, contactos=(c1, c2))

def test_contacto_con_otro_ancho():
    with pytest.raises(ValueError, match="contacto"):
        Modelo(SUP, (SUELO, SUELO), y_fondo=0, contactos=(Polilinea(((0, 5), (30, 5))),))

def test_fondo_sobre_el_terreno():
    with pytest.raises(ValueError, match="fondo"):
        Modelo(SUP, (SUELO,), y_fondo=12)

def test_casos_acads_se_construyen():
    from casos_geometria import ACADS_1A, ACADS_1C, ACADS_1D, YAMAGAMI
    assert len(ACADS_1C["modelo"].materiales) == 3
    assert ACADS_1C["modelo"].contacto_recortado(1, 35) == pytest.approx(26.0)   # B en x=35, bajo el talud
