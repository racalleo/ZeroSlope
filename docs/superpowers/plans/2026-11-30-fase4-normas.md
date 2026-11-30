# Fase 4: normas. Plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Que cada norma (NEC, NSR-10, CE.020 y Personalizada):
- diga qué datos pide;
- calcule kh con su procedimiento paso a paso;
- entregue los FS mínimos según la condición (permanente o temporal), con las citas del documento oficial.

Además, verificar un FS contra esos mínimos.

**Architecture:**
- Paquete `taludes/motor/normas/`:
  - `base.py`: tipos comunes y `verificar()`;
  - `nec.py`, `nsr10.py`, `ce020.py`, `personalizada.py`: un módulo por norma;
  - `__init__.py`: el registro `NORMAS`.
- Los valores salen **solo** de `docs/bases_de_calculo.md`, secciones 7 y 7b, que se verificaron en los PDF oficiales.
  Cada valor se guarda junto a su `Cita`.

**Tech Stack:** Python 3.14 (biblioteca estándar), pytest.

**Spec:** `docs/superpowers/specs/2026-11-28-programa-taludes-design.md`, sección 8 (normas) y decisión 7 (sismicidad
por listas).

## Global Constraints

- Español en todo texto visible; separador " - ", nunca " · ". Python puro.
- **Ningún valor que no esté en `docs/bases_de_calculo.md`.** Si falta uno, se detiene y se reporta: nunca se inventa
  ni se completa de memoria.
- La condición se escribe `"permanente"` o `"temporal"`. Cualquier otro valor da `ValueError`.
- El perfil de suelo F (NEC y NSR-10) da `ValueError` con el mensaje "el perfil F requiere un estudio especial de
  respuesta de sitio".
- kh se redondea **solo al mostrarlo**. Internamente se guarda el valor exacto.

## Review Focus

1. **Datos fuera de rango o faltantes** (zona inexistente, Aa = 0.8, kh = 1.2, relación K_ST/a_max menor que el mínimo
   de la tabla, falta un campo requerido): `ValueError` en español que nombra el campo.
2. **NEC zona VI con Z > 0.50** (la tabla dice "≥ 0.50"): se acepta el Z que da el usuario, si es ≥ 0.50, y la memoria
   cita la Tabla 19.
3. **Interpolación de Fa en NSR-10:** los extremos (Aa ≤ 0.1 y ≥ 0.5) usan el valor de la columna; los intermedios
   interpolan en línea recta.
4. **Condición temporal:**
   - NEC: kh al 50 % y FS 1.30 / 1.00.
   - NSR-10: K_ST al 50 % y FS 1.25 / 1.00.
   - CE.020: los mismos 1.5 / 1.25 en las dos condiciones, porque la norma no las distingue.
5. **Cada paso del procedimiento de kh tiene cita**, salvo los que da el usuario.

---

## Interfaces (`taludes/motor/normas/base.py`)

```python
@dataclass(frozen=True)
class Cita:          norma: str; referencia: str          # ("NEC-SE-GC 2015", "Tabla 5")
@dataclass(frozen=True)
class Campo:         clave: str; etiqueta: str; tipo: str   # tipo: "lista" | "numero"
                     opciones: tuple[str, ...] = (); minimo: float | None = None; maximo: float | None = None
                     defecto: str | float | None = None; unidad: str = ""; ayuda: str = ""
@dataclass(frozen=True)
class Paso:          descripcion: str; formula: str; valor: float; cita: Cita | None   # None = dato del usuario
@dataclass(frozen=True)
class CoeficienteSismico: kh: float; pasos: tuple[Paso, ...]
@dataclass(frozen=True)
class FsMinimos:     estatico: float; pseudoestatico: float; citas: tuple[Cita, ...]
@dataclass(frozen=True)
class Verificacion:  fs: float | None; minimo: float; cumple: bool; margen: float | None   # margen = fs/minimo − 1

class Norma(Protocol):
    codigo: str; nombre: str; pais: str
    def campos(self) -> tuple[Campo, ...]
    def coeficiente_sismico(self, datos: Mapping[str, object], condicion: str) -> CoeficienteSismico
    def fs_minimos(self, condicion: str, datos: Mapping[str, object] | None = None) -> FsMinimos

def verificar(fs: float | None, minimo: float) -> Verificacion   # fs None -> cumple False, margen None
```
`taludes/motor/normas/__init__.py` exporta los tipos, `verificar` y
`NORMAS: dict[str, Norma] = {"NEC": ..., "NSR-10": ..., "CE.020": ..., "Personalizada": ...}`.

## Contenido de cada norma (todos los valores, de `docs/bases_de_calculo.md`)

**NEC** (país Ecuador).
- **Campos:**
  - `zona`: lista I a VI;
  - `z_vi`: número ≥ 0.50, por defecto 0.50; se usa solo en la zona VI, con la ayuda "valor de la Tabla 19 para la
    población";
  - `perfil`: lista A a F.
- **Procedimiento:**
  1. Z de la Tabla 1 (NEC-SE-DS 3.1.1);
  2. Fa de la Tabla 3 (NEC-SE-DS 3.2.2);
  3. `a_max = Z·Fa`;
  4. `kh = 0.6·a_max` (NEC-SE-GC, Tabla 4, nota (*));
  5. en condición temporal, un paso más: `kh ×0.5` (NEC-SE-GC, Tabla 5, "50 % de Diseño").
- **FS:**
  - permanente: 1.50 / 1.05, cita Tabla 5;
  - temporal: 1.30 / 1.00, cita Tabla 5. Además, la cita "Tabla 4 (1.25); se adopta el más exigente".

**NSR-10** (país Colombia).
- **Campos:**
  - `aa`: número de 0.05 a 0.50, con la ayuda "Apéndice A-4 o mapa A.2.3-2";
  - `perfil`: lista A a F;
  - `grupo_uso`: lista I a IV;
  - `material`: lista con las 4 filas de la Tabla H.5.2-1;
  - `relacion`: número opcional. Su mínimo es el de la fila elegida y su máximo 1.0; por defecto, el mínimo.
- **Procedimiento:**
  1. Fa de la Tabla A.2.4-3, interpolado según A.2.4.5.5;
  2. I de la Tabla A.2.5-1;
  3. `a_max = Aa·Fa·I` (figura A.2.6-1, Sa en T = 0; H.5.2.5);
  4. `K_ST = relación·a_max` (Tabla H.5.2-1);
  5. en condición temporal: `×0.5` (Tabla H.2.4-1, nota (*)).
- **FS:** diseño 1.50 / 1.05 y construcción 1.25 / 1.00, cita Tabla H.2.4-1.

**CE.020** (país Perú).
- **Campos:** `kh`, número en [0, 1).
- **Procedimiento:** un solo paso: "kh definido por el profesional para un sismo de 475 años de periodo de retorno",
  sin cita de fórmula.
- **Citas:** solo la del criterio, CE.020 art. 7.1.1.
- **FS:** 1.5 / 1.25 en las dos condiciones, cita art. 7.1.1.
- **Ruling del planificador:** la ayuda opcional para calcular kh desde la Z de la E.030 (spec 8) se aplaza, porque la
  E.030 no está verificada. Queda anotada como pendiente.

**Personalizada** (país "Cualquiera").
- **Campos:** `kh` en [0, 1), `fs_estatico` > 1.0 y `fs_pseudo` ≥ 1.0. Valores por defecto: 0, 1.5 y 1.05.
- `fs_minimos(condicion, datos=None)`: si hay datos, usa sus valores. Esta firma admite el argumento `datos` solo en
  Personalizada. Las demás normas lo aceptan y lo ignoran, así que **todas** las normas usan la firma
  `fs_minimos(condicion, datos=None)`.
- Todas las citas son "valor definido por el usuario".

---

### Task 1: Tipos comunes, verificar y NEC

**Files:** Create `taludes/motor/normas/__init__.py`, `base.py`, `nec.py`. Test: `tests/test_normas_nec.py`.

- [ ] **Step 1: Pruebas que fallan**

```python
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

def test_condicion_invalida():
    with pytest.raises(ValueError, match="condición"):
        NEC.fs_minimos("eterna")

def test_verificar():
    v = verificar(1.6, 1.5)
    assert v.cumple and v.margen == pytest.approx(1.6 / 1.5 - 1)
    assert not verificar(1.4, 1.5).cumple
    n = verificar(None, 1.5)
    assert not n.cumple and n.margen is None
```

- [ ] **Step 2:** `python -m pytest tests/test_normas_nec.py -q`. Expected: FAIL (`ModuleNotFoundError`).
- [ ] **Step 3:** Implementar base.py, nec.py y el registro, por ahora solo con "NEC".
- [ ] **Step 4:** `python -m pytest -q`. Expected: todas pasan.
- [ ] **Step 5:** Commit `Normas: tipos comunes, verificación y NEC (NEC-SE-GC / NEC-SE-DS)`.

### Task 2: NSR-10, CE.020 y Personalizada

**Files:** Create `nsr10.py`, `ce020.py`, `personalizada.py`. Modify `normas/__init__.py`. Test: `tests/test_normas_otras.py`.

- [ ] **Step 1: Pruebas que fallan**

```python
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
```

- [ ] **Step 2:** Ejecutar. Expected: FAIL (`KeyError: 'NSR-10'`).
- [ ] **Step 3:** Implementar. La opción `material` usa el texto exacto de las 4 filas de la Tabla H.5.2-1.
- [ ] **Step 4:** `python -m pytest -q`. Expected: todas pasan.
- [ ] **Step 5:** Commit `Normas: NSR-10, CE.020 y Personalizada`.

### Task 3: Estado

- [ ] **Step 1:** En `CLAUDE.md`, la fase 4 queda "lista para revisión del autor". En la tabla de pendientes de
  `docs/bases_de_calculo.md`, agregar: "Ayuda de kh desde la E.030 (Perú) pendiente de verificar la norma".
- [ ] **Step 2:** `python -m pytest -q`. Expected: todas pasan. Commit `Fase 4 lista para revisión`.
