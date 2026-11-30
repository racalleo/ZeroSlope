import math
import pytest
from taludes.motor.normas import NORMAS

NSR = NORMAS["NSR-10"]
BASE = {"aa": 0.25, "perfil": "D", "grupo_uso": "I", "material": "suelos"}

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

def test_todas_las_normas_declaran_campos_y_citan():
    for codigo, n in NORMAS.items():
        datos = {"fs_estatico": 1.5, "fs_pseudo": 1.05} if codigo == "Personalizada" else None
        assert n.campos() and n.fs_minimos("permanente", datos).citas, codigo


# --- correcciones de revisión ---
def test_nsr10_paso_relacion_con_cita_de_tabla():
    c = NSR.coeficiente_sismico({"aa": 0.25, "perfil": "D", "grupo_uso": "I", "material": "suelos"}, "permanente")
    paso = [p for p in c.pasos if "K_ST/a_max" in p.formula and "=" not in p.formula][0]
    assert paso.valor == 0.80 and paso.cita is not None and "H.5.2-1" in paso.cita.referencia
    assert "Suelos, enrocados" in paso.descripcion

def test_nsr10_relacion_del_usuario_sin_cita():
    c = NSR.coeficiente_sismico({**BASE, "relacion": 0.9}, "permanente")
    paso = [p for p in c.pasos if "K_ST/a_max" in p.formula and "=" not in p.formula][0]
    assert paso.valor == 0.9 and paso.cita is None and "usuario" in paso.descripcion

def test_nsr10_claves_cortas_y_etiquetas():
    campo = [c for c in NSR.campos() if c.clave == "material"][0]
    assert campo.opciones == ("suelos", "roca", "amplificacion_1d", "amplificacion_2d")
    assert len(campo.etiquetas) == len(campo.opciones) and all(len(e) > 20 for e in campo.etiquetas)
    for clave, rel in zip(campo.opciones, (0.80, 1.00, 0.67, 0.50)):
        assert NSR.coeficiente_sismico({**BASE, "material": clave}, "permanente").kh == pytest.approx(rel * 0.25 * 1.3)

def test_limites_superiores_declarados_y_aplicados():
    nec = NORMAS["NEC"]
    z = [c for c in nec.campos() if c.clave == "z_vi"][0]
    assert z.maximo == 1.0
    with pytest.raises(ValueError, match="z_vi"):
        nec.coeficiente_sismico({"zona": "VI", "z_vi": 1.5, "perfil": "D"}, "permanente")
    pers = NORMAS["Personalizada"]
    for clave in ("fs_estatico", "fs_pseudo"):
        assert [c for c in pers.campos() if c.clave == clave][0].maximo == 10.0
        with pytest.raises(ValueError, match=clave):
            pers.fs_minimos("permanente", {"fs_estatico": 1.5, "fs_pseudo": 1.05, clave: 11.0})

@pytest.mark.parametrize("x", [math.inf, -math.inf, math.nan])
def test_no_finitos_rechazados(x):
    with pytest.raises(ValueError, match="kh"):
        NORMAS["CE.020"].coeficiente_sismico({"kh": x}, "permanente")
    with pytest.raises(ValueError, match="z_vi"):
        NORMAS["NEC"].coeficiente_sismico({"zona": "VI", "z_vi": x, "perfil": "D"}, "permanente")

@pytest.mark.parametrize("codigo", ["CE.020", "Personalizada"])
def test_kh_obligatorio(codigo):
    n = NORMAS[codigo]
    assert [c for c in n.campos() if c.clave == "kh"][0].defecto is None
    with pytest.raises(ValueError, match="kh"):
        n.coeficiente_sismico({}, "permanente")

@pytest.mark.parametrize("datos", [None, {}, {"fs_estatico": 1.5}, {"fs_pseudo": 1.05}])
def test_personalizada_exige_fs(datos):
    with pytest.raises(ValueError, match="debe definir"):
        NORMAS["Personalizada"].fs_minimos("permanente", datos)
