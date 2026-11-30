import pytest
from taludes.motor.normas import NORMAS

NSR = NORMAS["NSR-10"]
BASE = {"aa": 0.25, "perfil": "D", "grupo_uso": "I", "material": "Suelos, enrocados y macizos rocosos muy fracturados (RQD < 50%)"}

def test_nsr10_interpola_fa_y_usa_relacion_minima():
    c = NSR.coeficiente_sismico(BASE, "permanente")
    assert c.kh == pytest.approx(0.80 * 0.25 * 1.3 * 1.0)      # Fa(D, 0.25) = 1.3

@pytest.mark.parametrize("aa, fa", [(0.05, 1.6), (0.10, 1.6), (0.35, 1.15), (0.50, 1.0)])
def test_nsr10_fa_en_extremos_e_intermedios(aa, fa):
    c = NSR.coeficiente_sismico({**BASE, "aa": aa}, "permanente")
    assert c.kh == pytest.approx(0.80 * aa * fa)

def test_nsr10_importancia_y_relacion_dada():
    c = NSR.coeficiente_sismico({**BASE, "grupo_uso": "IV", "relacion": 0.9}, "permanente")
    assert c.kh == pytest.approx(0.9 * 0.25 * 1.3 * 1.5)

def test_nsr10_relacion_menor_al_minimo():
    with pytest.raises(ValueError, match="relacion"):
        NSR.coeficiente_sismico({**BASE, "relacion": 0.7}, "permanente")

def test_nsr10_temporal():
    assert NSR.coeficiente_sismico(BASE, "temporal").kh == pytest.approx(0.5 * 0.26)
    m = NSR.fs_minimos("temporal")
    assert (m.estatico, m.pseudoestatico) == (1.25, 1.00)
    assert (NSR.fs_minimos("permanente").estatico, NSR.fs_minimos("permanente").pseudoestatico) == (1.50, 1.05)

@pytest.mark.parametrize("aa", [0.0, 0.8])
def test_nsr10_aa_fuera_de_rango(aa):
    with pytest.raises(ValueError, match="aa"):
        NSR.coeficiente_sismico({**BASE, "aa": aa}, "permanente")

def test_nsr10_perfil_f():
    with pytest.raises(ValueError, match="estudio especial de respuesta de sitio"):
        NSR.coeficiente_sismico({**BASE, "perfil": "F"}, "permanente")

def test_nsr10_opciones_de_material_unicas():
    ops = [c for c in NSR.campos() if c.clave == "material"][0].opciones
    assert len(ops) == 4 and len(set(ops)) == 4

def test_ce020():
    ce = NORMAS["CE.020"]
    assert ce.coeficiente_sismico({"kh": 0.2}, "permanente").kh == 0.2
    for cond in ("permanente", "temporal"):
        m = ce.fs_minimos(cond)
        assert (m.estatico, m.pseudoestatico) == (1.5, 1.25)
    with pytest.raises(ValueError, match="kh"):
        ce.coeficiente_sismico({"kh": 1.2}, "permanente")

def test_personalizada():
    p = NORMAS["Personalizada"]
    assert p.coeficiente_sismico({"kh": 0.15}, "permanente").kh == 0.15
    m = p.fs_minimos("permanente", {"fs_estatico": 1.4, "fs_pseudo": 1.1})
    assert (m.estatico, m.pseudoestatico) == (1.4, 1.1)
    d = p.fs_minimos("permanente")
    assert (d.estatico, d.pseudoestatico) == (1.5, 1.05)

def test_todas_las_normas_declaran_campos_y_citan():
    for codigo, n in NORMAS.items():
        assert n.campos() and n.fs_minimos("permanente").citas, codigo
