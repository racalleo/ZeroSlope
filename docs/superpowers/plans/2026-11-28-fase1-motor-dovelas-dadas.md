# Fase 1: motor con dovelas dadas. Plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Calcular el FS de un círculo con una lista de dovelas ya definida, con Fellenius (dos variantes) y Bishop
simplificado, en condición estática y pseudo-estática y con momento externo. El motor se valida contra el ejemplo de
Maple y las fallas A, B y C del informe de la PUCE.

**Architecture:** Paquete Python puro `taludes/motor/`, sin Qt ni numpy. `modelo.py` define `Dovela` (datos de
entrada validados). `metodos.py` define `fellenius()`, `bishop()` y los tipos de resultado. Los casos de validación
viven en `tests/casos.py` y se usan como pruebas pytest. Un script de validación genera la tabla de diferencias en %
que revisa el autor.

**Tech Stack:** Python 3.14, biblioteca estándar (`math`, `dataclasses`), pytest 9.

**Spec:** `docs/superpowers/specs/2026-11-28-programa-taludes-design.md` (secciones 7.2, 7.3, 11 y 12, fase 1),
con las fórmulas en `docs/bases_de_calculo.md` (secciones 3 a 6 y 8).

## Global Constraints

- Todo texto visible (mensajes de error, avisos, nombres de la API) en **español**. Separador " - ", nunca " · ".
- Unidades MKS: m, tonf (por metro de profundidad), tonf/m³, tonf/m², grados. Los momentos divididos por R quedan en
  tonf. El motor no convierte unidades: los casos en kN (Maple) funcionan igual porque FS es adimensional.
- Ángulos en **grados** en la API pública. Radianes solo dentro de las funciones.
- El motor **no importa Qt ni numpy**.
- Tolerancias de validación: **≤ 0.5 %** frente al ejemplo de Maple y las tablas de la PUCE (mismas dovelas).
- Fellenius predeterminado: variante **clásica** `u·Δl`. La variante del informe de la PUCE (`u·Δl·cos²α`, Hvorslev)
  se llama `"hvorslev"`.
- Bishop: arranca con el FS de Fellenius clásico, tolerancia **1e-4**, máximo **100** iteraciones, aviso si algún
  **m_α < 0.2**.
- Nunca devolver un FS sin avisar cuando el cálculo no es fiable (antiobjetivo del spec).

## Review Focus

1. **Datos imposibles en una dovela** (b ≤ 0, |α| ≥ 90°, φ' fuera de [0°, 90°), c' < 0, W < 0, u < 0): se espera un
   `ValueError` con mensaje en español que diga qué campo y qué valor. Nunca un FS calculado con datos así.
2. **Bishop con dovelas del pie muy inclinadas y φ' alto:** si arranca con el FS de Fellenius, m_α sale ≤ 0 aunque
   exista una solución válida con un FS mayor. Se espera que encuentre esa solución, con el aviso `m_alfa_bajo`. Si no
   existe ninguna solución con todos los m_α > 0, se espera `fs = None` y el aviso `m_alfa_no_positivo`. Nunca un FS
   negativo o infinito.
3. **Momento actuante ≤ 0** (todas las dovelas con α ≤ 0, sin sismo): se espera `fs = None` y el aviso
   `sin_momento_actuante`, no una división por cero.
4. **Bishop que no converge en 100 iteraciones:** se espera el último valor con el aviso `sin_convergencia`.
5. **Presión de poros mayor que la normal** (normal efectiva negativa en una dovela): se espera el FS calculado sin
   recortar y el aviso `normal_efectiva_negativa` con el número de la dovela.

Cada punto tiene su prueba en la tarea que lo implementa (tareas 1, 2 y 3).

---

## Estructura de archivos

| Archivo | Responsabilidad |
|---|---|
| `taludes/__init__.py` | Paquete; exporta `__version__ = "0.1.0"` |
| `taludes/motor/__init__.py` | Reexporta `Dovela`, `fellenius`, `bishop`, `ResultadoFS`, `FilaDovela`, `Aviso` |
| `taludes/motor/modelo.py` | `Dovela` (dataclass validada) |
| `taludes/motor/metodos.py` | `Aviso`, `FilaDovela`, `ResultadoFS`, `fellenius()`, `bishop()` |
| `tests/casos.py` | Datos de los casos Maple y PUCE A, B, C, con sus FS esperados |
| `tests/test_modelo.py`, `tests/test_fellenius.py`, `tests/test_bishop.py` | Pruebas |
| `docs/fuentes/validacion_fase1.py` | Genera `docs/validacion/fase1.md` (tabla de diferencias en %) |
| `pyproject.toml`, `.gitignore`, `CLAUDE.md` | Configuración del proyecto y guía para trabajar con el autor |

---

### Task 1: Proyecto, repositorio y modelo `Dovela`

**Files:**
- Create: `pyproject.toml`, `.gitignore`, `CLAUDE.md`, `taludes/__init__.py`, `taludes/motor/__init__.py`,
  `taludes/motor/modelo.py`
- Test: `tests/test_modelo.py`

**Interfaces:**
- Produces:
  ```python
  @dataclass(frozen=True)
  class Dovela:
      b: float            # ancho horizontal (m), > 0
      alfa: float         # inclinación de la base (grados), -90 < alfa < 90; positiva si la base sube hacia la cresta
      W: float            # peso (tonf/m), >= 0
      c: float            # cohesión efectiva c' (tonf/m²), >= 0
      phi: float          # ángulo de fricción efectivo φ' (grados), 0 <= phi < 90
      u: float = 0.0      # presión de poros en la base (tonf/m²), >= 0
      d: float = 0.0      # brazo vertical de la fuerza sísmica: centro del círculo a centroide (m)
      dl: float | None = None  # longitud de la base (m); si es None se calcula b / cos(alfa)
      # propiedad: largo_base -> float (dl si se dio, si no b/cos(alfa))
  ```

- [ ] **Step 1: Inicializar el repositorio y la configuración**

  - `git init` en la carpeta del proyecto, rama `main`.
  - `.gitignore`: `__pycache__/`, `.pytest_cache/`, `*.pyc`, `dist/`, `build/`, `.venv/`.
  - `pyproject.toml`: proyecto `taludes` 0.1.0, `requires-python = ">=3.12"`, `[tool.pytest.ini_options] testpaths = ["tests"]`.
  - `CLAUDE.md`, con el formato del de `..\Beam_Design_py\CLAUDE.md`, con:
    - **Cómo trabajar con el autor:**
      - Responder siempre en español.
      - Trabajar por fases aprobadas.
      - Unidades MKS.
      - Marca COTA CERO: #08FE75 con negro; " - " y nunca " · ".
      - Verificar cada valor normativo en el documento oficial.
      - Validar con diferencias en %.
    - **Cómo ejecutar las pruebas:** `python -m pytest -q`.
    - **Enlaces:** al spec y a `docs/bases_de_calculo.md`.
    - **Estado de las fases:** tabla de la sección 12 del spec, con la fase 1 en curso.

- [ ] **Step 2: Escribir las pruebas que fallan**

```python
# tests/test_modelo.py
import math
import pytest
from taludes.motor import Dovela

def test_largo_base_se_calcula_con_b_y_alfa():
    d = Dovela(b=6.39, alfa=-42.62, W=29.93, c=6.5, phi=0.0)
    assert d.largo_base == pytest.approx(6.39 / math.cos(math.radians(42.62)))

def test_largo_base_dado_se_respeta():
    d = Dovela(b=6.39, alfa=-42.62, W=29.93, c=6.5, phi=0.0, dl=8.68)
    assert d.largo_base == 8.68

@pytest.mark.parametrize("campo, valor", [
    ("b", 0.0), ("b", -1.0), ("alfa", 90.0), ("alfa", -90.0), ("W", -0.1),
    ("c", -0.1), ("phi", -1.0), ("phi", 90.0), ("u", -0.1), ("dl", 0.0),
])
def test_datos_imposibles_dan_error_en_espanol(campo, valor):
    datos = dict(b=5.0, alfa=10.0, W=50.0, c=2.0, phi=30.0)
    datos[campo] = valor
    with pytest.raises(ValueError, match=campo):
        Dovela(**datos)
```

- [ ] **Step 3: Ejecutar y verificar que fallan**

Run: `python -m pytest tests/test_modelo.py -q`
Expected: FAIL (`ModuleNotFoundError: No module named 'taludes'`)

- [ ] **Step 4: Implementar `Dovela` en `taludes/motor/modelo.py`**

Validación en `__post_init__`. El mensaje nombra el campo y el valor, por ejemplo:
`"b debe ser mayor que 0 (se recibió 0.0)"`. La propiedad `largo_base` devuelve `dl` o `b / cos(radians(alfa))`.
Los paquetes `taludes` y `taludes.motor` reexportan lo que dice la estructura de archivos (por ahora solo `Dovela`).

- [ ] **Step 5: Ejecutar y verificar que pasan**

Run: `python -m pytest tests/test_modelo.py -q`
Expected: 12 passed

- [ ] **Step 6: Commit**

```bash
git add .gitignore pyproject.toml CLAUDE.md taludes tests docs
git commit -m "Motor: modelo Dovela con validación de datos"
```

(Incluye en el primer commit `docs/` con el spec, las bases de cálculo y este plan. **No** se incluye `Marco_Teorico/`:
agregar `Marco_Teorico/` al `.gitignore`, porque el informe de la PUCE tiene datos personales de sus autores.)

---

### Task 2: Casos de validación y Fellenius

**Files:**
- Create: `tests/casos.py`, `taludes/motor/metodos.py`
- Modify: `taludes/motor/__init__.py` (reexportar lo nuevo)
- Test: `tests/test_fellenius.py`

**Interfaces:**
- Consumes: `Dovela` (Task 1).
- Produces:
  ```python
  @dataclass(frozen=True)
  class Aviso:
      codigo: str              # "m_alfa_bajo" | "m_alfa_no_positivo" | "sin_momento_actuante"
                               # | "sin_convergencia" | "normal_efectiva_negativa"
      mensaje: str             # texto en español para el usuario
      dovela: int | None = None  # número de dovela (1 = primera) o None si es global

  @dataclass(frozen=True)
  class FilaDovela:            # términos de cada dovela, en tonf (momentos / R); los usa la memoria
      numero: int
      actuante: float          # W·(1 − kv)·sin α
      sismo: float             # kh·W·d / R
      resistente: float        # término del numerador de esa dovela
      m_alfa: float | None     # solo Bishop

  @dataclass(frozen=True)
  class ResultadoFS:
      metodo: str              # "Fellenius (clásica)" | "Fellenius (Hvorslev)" | "Bishop simplificado"
      fs: float | None         # None si no se puede calcular (ver avisos)
      suma_resistente: float   # Σ resistente (tonf)
      suma_actuante: float     # Σ actuante + Σ sismo + M_externo / R (tonf)
      iteraciones: int         # 0 en Fellenius
      filas: tuple[FilaDovela, ...]
      avisos: tuple[Aviso, ...]

  def fellenius(dovelas: Sequence[Dovela], R: float, *, variante: str = "clasica",
                kh: float = 0.0, kv: float = 0.0, M_externo: float = 0.0) -> ResultadoFS
  ```
  `tests/casos.py` exporta `CASO_MAPLE`, `PUCE_A`, `PUCE_B`, `PUCE_C`: cada uno es un dict con `dovelas`
  (lista de `Dovela`), `R`, `M_externo`, `kh` y los FS esperados.

- [ ] **Step 1: Escribir `tests/casos.py` con los datos exactos**

Maple (`Marco_Teorico/simplifiedbishopmethodforslopestability.pdf`; kN, kPa):
- c = 20, φ = 30 y γ = 20 para todas las dovelas; `W = h·b·γ`; `dl` = None.
- R = 1.0: Maple no da R, y no influye sin sismo ni momento externo.

| b | h | α | u |
|---|---|---|---|
| 0.8 | 0.9 | 0 | 0 |
| 0.9 | 2.1 | 9 | 1.1 |
| 1.2 | 3.5 | 19 | 7.8 |
| 1.0 | 4.9 | 29 | 18.2 |
| 0.9 | 5.1 | 42 | 21.0 |

Esperados: Bishop **1.7755**, Fellenius clásica **1.6758**, Fellenius Hvorslev **1.7463**.

PUCE (`Marco_Teorico/Rev0_Grupo_C-Proyecto_Final.pdf`, tablas 10 a 21; tonf, m):
- `dl` = ΔL de la tabla, `u` = columna u y `d` = columna d_i de las tablas pseudo-estáticas.
- kh = **0.336** (0.6 · Z 0.5 · Fa 1.12).
- `M_externo` = (M_n/r) · R.

**PUCE_A**: R = 42.50, M_n/r = 0. Todas las dovelas tienen c = 6.50 y φ = 0.

| # | b | α | ΔL | W | u | d |
|---|---|---|---|---|---|---|
| 1 | 6.39 | -42.62 | 8.68 | 29.93 | 2.97 | 29.64 |
| 2 | 6.39 | -31.79 | 7.52 | 76.94 | 7.93 | 32.06 |
| 3 | 6.39 | -22.12 | 6.90 | 108.30 | 11.23 | 33.69 |
| 4 | 6.39 | -13.07 | 6.56 | 127.82 | 13.27 | 34.70 |
| 5 | 6.41 | -4.33 | 6.43 | 147.09 | 14.26 | 34.67 |
| 6 | 6.74 | 4.55 | 6.76 | 186.87 | 14.23 | 32.77 |
| 7 | 6.74 | 13.76 | 6.94 | 209.89 | 13.14 | 30.28 |
| 8 | 6.74 | 23.36 | 7.34 | 220.95 | 10.85 | 27.21 |
| 9 | 6.74 | 33.71 | 8.10 | 204.34 | 7.12 | 24.18 |
| 10 | 6.74 | 45.53 | 9.62 | 147.99 | 2.43 | 21.39 |
| 11 | 6.76 | 60.75 | 13.83 | 62.48 | 0.00 | 16.88 |

Esperados (informe): estático 2.03 con los tres métodos; pseudo-estático 0.91 con los tres.

**PUCE_B**: R = 46.60, M_n/r = 32.60. Todas las dovelas tienen c = 6.50 y φ = 0.

| # | b | α | ΔL | W | u | d |
|---|---|---|---|---|---|---|
| 1 | 5.00 | -22.06 | 5.39 | 17.98 | 2.50 | 41.87 |
| 2 | 5.00 | -15.56 | 5.19 | 49.53 | 7.14 | 40.61 |
| 3 | 5.00 | -9.26 | 5.07 | 76.56 | 11.13 | 40.39 |
| 4 | 5.00 | -3.08 | 5.01 | 99.37 | 14.56 | 39.22 |
| 5 | 5.43 | 3.34 | 5.44 | 129.01 | 17.55 | 37.708 |
| 6 | 5.43 | 10.07 | 5.51 | 137.05 | 18.64 | 36.44 |
| 7 | 5.43 | 16.94 | 5.68 | 126.52 | 17.49 | 35.79 |
| 8 | 5.43 | 24.07 | 5.95 | 110.10 | 15.45 | 34.77 |
| 9 | 5.43 | 31.62 | 6.38 | 89.05 | 12.55 | 33.34 |
| 10 | 5.43 | 39.86 | 7.07 | 61.30 | 8.60 | 31.39 |
| 11 | 5.40 | 49.24 | 8.27 | 23.18 | 3.16 | 28.71 |

Esperados (informe): estático 1.99 y pseudo-estático 0.93, con los tres métodos.

**PUCE_C**: R = 55.00, M_n/r = 32.96.

| # | b | α | ΔL | W | c | φ | u | d |
|---|---|---|---|---|---|---|---|---|
| 1 | 6.25 | -47.65 | 9.28 | 33.78 | 6.50 | 0 | 3.46 | 35.18 |
| 2 | 6.25 | -38.71 | 8.01 | 89.27 | 6.50 | 0 | 9.43 | 38.11 |
| 3 | 6.25 | -30.78 | 7.27 | 129.56 | 6.50 | 0 | 13.81 | 40.28 |
| 4 | 6.25 | -23.46 | 6.81 | 156.33 | 1.10 | 0 | 17.04 | 41.88 |
| 5 | 6.25 | -16.53 | 6.52 | 176.36 | 5.00 | 40 | 19.33 | 43.01 |
| 6 | 6.25 | -9.84 | 6.34 | 214.10 | 5.00 | 40 | 20.80 | 42.42 |
| 7 | 6.27 | -3.27 | 6.28 | 252.31 | 5.00 | 40 | 21.52 | 40.97 |
| 8 | 6.48 | 3.38 | 6.49 | 292.17 | 5.00 | 40 | 21.51 | 39.13 |
| 9 | 6.48 | 10.18 | 6.58 | 313.80 | 5.00 | 40 | 20.74 | 36.87 |
| 10 | 6.48 | 17.13 | 6.78 | 306.57 | 5.00 | 40 | 19.15 | 35.42 |
| 11 | 6.48 | 24.35 | 7.11 | 285.71 | 1.10 | 0 | 16.63 | 34.20 |
| 12 | 6.48 | 32.02 | 7.64 | 254.69 | 6.50 | 0 | 13.12 | 32.47 |
| 13 | 6.48 | 40.39 | 8.51 | 208.80 | 6.50 | 0 | 8.37 | 30.10 |
| 14 | 6.48 | 49.98 | 10.08 | 145.29 | 6.50 | 0 | 2.80 | 26.83 |
| 15 | 6.51 | 62.26 | 13.98 | 58.50 | 6.50 | 0 | 0.00 | 21.95 |

Esperados (informe):

| Método | Estático | Pseudo-estático |
|---|---|---|
| Fellenius Hvorslev | 2.90 | 1.16 |
| Bishop | 2.93 | 1.17 |

Fellenius clásica no tiene valor de referencia en el informe; se usa el calculado al escribir este plan, **2.842**.

- [ ] **Step 2: Escribir las pruebas que fallan**

```python
# tests/test_fellenius.py
import pytest
from taludes.motor import Dovela, fellenius
from casos import CASO_MAPLE, PUCE_A, PUCE_B, PUCE_C

def test_maple_fellenius_clasica():
    r = fellenius(CASO_MAPLE["dovelas"], CASO_MAPLE["R"])
    assert r.fs == pytest.approx(1.6758, rel=0.005)
    assert r.metodo == "Fellenius (clásica)"

def test_maple_fellenius_hvorslev():
    r = fellenius(CASO_MAPLE["dovelas"], CASO_MAPLE["R"], variante="hvorslev")
    assert r.fs == pytest.approx(1.7463, rel=0.005)

@pytest.mark.parametrize("caso, esperado", [(PUCE_A, 2.03), (PUCE_B, 1.99), (PUCE_C, 2.90)])
def test_puce_estatico_hvorslev(caso, esperado):
    r = fellenius(caso["dovelas"], caso["R"], variante="hvorslev", M_externo=caso["M_externo"])
    assert r.fs == pytest.approx(esperado, rel=0.005)

@pytest.mark.parametrize("caso, esperado", [(PUCE_A, 0.91), (PUCE_B, 0.93), (PUCE_C, 1.16)])
def test_puce_pseudoestatico_hvorslev(caso, esperado):
    r = fellenius(caso["dovelas"], caso["R"], variante="hvorslev", kh=0.336, M_externo=caso["M_externo"])
    assert r.fs == pytest.approx(esperado, rel=0.005)

def test_puce_c_clasica_es_mas_conservadora():
    r = fellenius(PUCE_C["dovelas"], PUCE_C["R"], M_externo=PUCE_C["M_externo"])
    assert r.fs == pytest.approx(2.842, rel=0.005)

def test_kv_equivale_a_reducir_el_peso():
    base = PUCE_C["dovelas"]
    r1 = fellenius(base, 55.0, kh=0.2, kv=0.1)
    reducidas = [Dovela(b=d.b, alfa=d.alfa, W=d.W * 0.9, c=d.c, phi=d.phi, u=d.u, d=d.d, dl=d.dl) for d in base]
    r2 = fellenius(reducidas, 55.0, kh=0.2 / 0.9)
    assert r1.fs == pytest.approx(r2.fs, rel=1e-9)

def test_filas_y_sumas_cuadran():
    r = fellenius(PUCE_A["dovelas"], PUCE_A["R"], variante="hvorslev")
    assert len(r.filas) == 11
    assert r.suma_actuante == pytest.approx(284.31, abs=0.05)   # Σ M_act del informe
    assert r.suma_resistente == pytest.approx(576.47, abs=0.2)  # Σ M_res del informe
    assert r.fs == pytest.approx(r.suma_resistente / r.suma_actuante)

def test_sin_momento_actuante_no_divide_por_cero():
    dovelas = [Dovela(b=2, alfa=-20, W=10, c=1, phi=30), Dovela(b=2, alfa=0, W=10, c=1, phi=30)]
    r = fellenius(dovelas, 10.0)
    assert r.fs is None
    assert [a.codigo for a in r.avisos] == ["sin_momento_actuante"]

def test_normal_efectiva_negativa_avisa_sin_recortar():
    # Dovela 1: N' = 10·cos30 − 6·2/cos30 = −5.20 < 0
    dovelas = [Dovela(b=2, alfa=30, W=10, c=1, phi=30, u=6), Dovela(b=2, alfa=10, W=100, c=1, phi=30)]
    r = fellenius(dovelas, 10.0)
    assert r.fs == pytest.approx(2.6022, rel=1e-3)
    assert [(a.codigo, a.dovela) for a in r.avisos] == [("normal_efectiva_negativa", 1)]

@pytest.mark.parametrize("kwargs", [{"variante": "otra"}, {"kh": -0.1}, {"kv": 1.0}])
def test_parametros_invalidos(kwargs):
    with pytest.raises(ValueError):
        fellenius(PUCE_A["dovelas"], 42.5, **kwargs)

def test_lista_vacia_o_radio_invalido():
    with pytest.raises(ValueError):
        fellenius([], 10.0)
    with pytest.raises(ValueError):
        fellenius(PUCE_A["dovelas"], 0.0)
```

(Para que `from casos import ...` funcione, agregar `pythonpath = ["tests"]` en `[tool.pytest.ini_options]`.)

- [ ] **Step 3: Ejecutar y verificar que fallan**

Run: `python -m pytest tests/test_fellenius.py -q`
Expected: FAIL (`ImportError: cannot import name 'fellenius'`)

- [ ] **Step 4: Implementar `fellenius()` en `taludes/motor/metodos.py`**

Para cada dovela, con W' = W·(1 − kv):

```
actuante_i   = W'·sin α
sismo_i      = kh·W·d / R
N'_i         = W'·cos α − u·Δl            (clásica)
N'_i         = W'·cos α − u·Δl·cos² α     (hvorslev)
resistente_i = c·Δl + N'_i·tan φ
FS           = Σ resistente / (Σ actuante + Σ sismo + M_externo / R)
```

Reglas:
- Si `N'_i < 0` y `φ > 0`, aviso `normal_efectiva_negativa` con el número de la dovela; el valor no se recorta.
- Si el denominador es ≤ 0: `fs = None` y aviso `sin_momento_actuante`.
- Valores válidos de los parámetros: `variante` en {"clasica", "hvorslev"}, `0 ≤ kh < 1`, `0 ≤ kv < 1`, `R > 0` y
  lista no vacía. Si no se cumple, `ValueError` con mensaje en español.

- [ ] **Step 5: Ejecutar y verificar que pasan**

Run: `python -m pytest -q`
Expected: todas pasan (modelo + fellenius)

- [ ] **Step 6: Commit**

```bash
git add taludes tests pyproject.toml
git commit -m "Motor: Fellenius clásico y Hvorslev, validado con Maple y PUCE"
```

---

### Task 3: Bishop simplificado

**Files:**
- Modify: `taludes/motor/metodos.py`, `taludes/motor/__init__.py`
- Test: `tests/test_bishop.py`

**Interfaces:**
- Consumes: `Dovela`, `Aviso`, `FilaDovela`, `ResultadoFS`, `fellenius` (Task 2); `tests/casos.py`.
- Produces:
  ```python
  def bishop(dovelas: Sequence[Dovela], R: float, *, kh: float = 0.0, kv: float = 0.0,
             M_externo: float = 0.0, fs_inicial: float | None = None,
             tol: float = 1e-4, max_iter: int = 100) -> ResultadoFS
  ```

- [ ] **Step 1: Escribir las pruebas que fallan**

```python
# tests/test_bishop.py
import pytest
from taludes.motor import Dovela, bishop
from casos import CASO_MAPLE, PUCE_A, PUCE_B, PUCE_C

def test_maple_bishop():
    r = bishop(CASO_MAPLE["dovelas"], CASO_MAPLE["R"])
    assert r.fs == pytest.approx(1.7755, rel=0.005)
    assert r.metodo == "Bishop simplificado"
    assert 1 <= r.iteraciones <= 100
    assert all(f.m_alfa is not None for f in r.filas)

@pytest.mark.parametrize("caso, estatico, pseudo", [
    (PUCE_A, 2.03, 0.91), (PUCE_B, 1.99, 0.93), (PUCE_C, 2.93, 1.17)])
def test_puce_bishop(caso, estatico, pseudo):
    r = bishop(caso["dovelas"], caso["R"], M_externo=caso["M_externo"])
    assert r.fs == pytest.approx(estatico, rel=0.005)
    r = bishop(caso["dovelas"], caso["R"], kh=0.336, M_externo=caso["M_externo"])
    assert r.fs == pytest.approx(pseudo, rel=0.005)

def test_con_phi_cero_bishop_igual_a_fellenius():
    from taludes.motor import fellenius
    a = bishop(PUCE_A["dovelas"], 42.5).fs
    b = fellenius(PUCE_A["dovelas"], 42.5).fs
    assert a == pytest.approx(b, rel=1e-9)

def test_fs_inicial_no_cambia_el_resultado():
    a = bishop(CASO_MAPLE["dovelas"], 1.0).fs
    b = bishop(CASO_MAPLE["dovelas"], 1.0, fs_inicial=3.0).fs
    assert a == pytest.approx(b, abs=2e-4)

def test_pie_empinado_converge_y_avisa_m_alfa_bajo():
    # Fellenius da 1.405, y ahí m_α de la dovela 1 es negativo (límite m_α > 0: FS > tan62·tan38 = 1.469).
    # La solución válida es FS = 2.4475 con m_α,1 = 0.188.
    dovelas = [Dovela(b=1, alfa=-62, W=8, c=0.5, phi=38), Dovela(b=4, alfa=40, W=80, c=2, phi=38)]
    r = bishop(dovelas, 10.0)
    assert r.fs == pytest.approx(2.4475, rel=1e-3)
    assert r.filas[0].m_alfa == pytest.approx(0.188, abs=2e-3)
    assert [(a.codigo, a.dovela) for a in r.avisos] == [("m_alfa_bajo", 1)]

def test_sin_solucion_con_m_alfa_positivo():
    # La dovela 1 tiene resistencia negativa (c = 0, u·b > W): cerca del límite su término tiende a −∞.
    dovelas = [Dovela(b=1, alfa=-62, W=8, c=0, phi=38, u=20), Dovela(b=4, alfa=40, W=80, c=2, phi=38)]
    r = bishop(dovelas, 10.0)
    assert r.fs is None
    assert any(a.codigo == "m_alfa_no_positivo" and a.dovela == 1 for a in r.avisos)

def test_sin_convergencia_avisa():
    r = bishop(CASO_MAPLE["dovelas"], 1.0, max_iter=1, tol=1e-12)
    assert any(a.codigo == "sin_convergencia" for a in r.avisos)
    assert r.fs is not None

def test_sin_momento_actuante():
    dovelas = [Dovela(b=2, alfa=-20, W=10, c=1, phi=30)]
    r = bishop(dovelas, 10.0)
    assert r.fs is None
    assert any(a.codigo == "sin_momento_actuante" for a in r.avisos)
```

- [ ] **Step 2: Ejecutar y verificar que fallan**

Run: `python -m pytest tests/test_bishop.py -q`
Expected: FAIL (`ImportError: cannot import name 'bishop'`)

- [ ] **Step 3: Implementar `bishop()` en `taludes/motor/metodos.py`**

Con W' = W·(1 − kv):

```
m_α,i        = cos α + sin α · tan φ / FS
resistente_i = (c·b + (W' − u·b)·tan φ) / m_α,i
FS_nuevo     = Σ resistente / (Σ W'·sin α + Σ kh·W·d / R + M_externo / R)
```

**Algoritmo.** No queda determinado por la firma; es el que fijan las pruebas.

1. **Límite inferior.** `FS_lim = max(0, max_i(−tan α_i · tan φ_i))` sobre las dovelas con α < 0. Para FS > FS_lim,
   todos los m_α son > 0.
2. **Inicio.** `FS₀ = fs_inicial` si se dio; si no, el FS de `fellenius(..., variante="clasica")` con los mismos kh, kv
   y M_externo (si es None o ≤ 0, se usa 1.0). Después, `FS₀ = max(FS₀, 1.05·FS_lim)`. Así, en el caso del pie
   empinado se arranca por encima del límite.
3. **Punto fijo.** Se itera `FS ← FS_nuevo` hasta `|FS_nuevo − FS| < tol`. Cada evaluación cuenta como una iteración.
4. **Bisección.** Si un iterado cae en FS ≤ FS_lim, se resuelve `g(FS) = FS_nuevo(FS) − FS = 0` por bisección en
   (FS_lim, FS_alto]. FS_alto empieza en `max(2·FS_lim, 5)` y se duplica mientras g(FS_alto) > 0, hasta 1000.
   - Si `g` cerca del límite (FS_lim·(1 + 1e-9)) es < 0, no hay raíz: `fs = None` y aviso `m_alfa_no_positivo` en la
     dovela que define FS_lim.
5. **Al terminar:**
   - aviso `m_alfa_bajo` por cada dovela con `0 < m_α < 0.2`;
   - aviso `sin_convergencia` si se llegó a `max_iter`, devolviendo el último FS.
6. **Denominador ≤ 0:** se revisa **antes de iterar**. Si se cumple, es igual que en Fellenius (`fs = None` y aviso
   `sin_momento_actuante`).
7. **Filas:** `m_alfa` es el de la solución final.

- [ ] **Step 4: Ejecutar y verificar que pasan**

Run: `python -m pytest -q`
Expected: todas pasan

- [ ] **Step 5: Commit**

```bash
git add taludes tests
git commit -m "Motor: Bishop simplificado iterativo con avisos de m_alfa y convergencia"
```

---

### Task 4: Reporte de validación de la fase 1

**Files:**
- Create: `docs/fuentes/validacion_fase1.py`, `docs/validacion/fase1.md` (generado)
- Modify: `CLAUDE.md` (estado de la fase 1 y comando del reporte)

**Interfaces:**
- Consumes: `fellenius`, `bishop` (Tasks 2 y 3); `tests/casos.py`.
- Produces: `docs/validacion/fase1.md`.

- [ ] **Step 1: Escribir el script**

`python docs/fuentes/validacion_fase1.py` reescribe `docs/validacion/fase1.md`. El archivo tiene una tabla con estas
columnas:

| Caso | Condición | Método | FS referencia | Fuente | FS programa | Diferencia (%) |
|---|---|---|---|---|---|---|

- Filas: Maple con Bishop y las dos variantes de Fellenius; PUCE A, B y C, estático y pseudo-estático, con Fellenius
  Hvorslev y con Bishop.
- Diferencia = (programa − referencia) / referencia · 100, con 2 decimales.
- Debajo de la tabla:
  - **Notas:** datos tomados de las tablas del informe; kh = 0.336; la diferencia viene del redondeo a 2 decimales
    del informe.
  - **Tabla de GEO5** del informe (tabla 22): solo como referencia; no es criterio de aprobación, según el spec.
- Separador " - ", nunca " · ".

- [ ] **Step 2: Ejecutarlo y verificar el resultado**

Run: `python docs/fuentes/validacion_fase1.py`
Expected: se crea `docs/validacion/fase1.md` y todas las diferencias son ≤ 0.5 % en valor absoluto.

- [ ] **Step 3: Actualizar `CLAUDE.md`** (fase 1 "lista para revisión del autor"; comando del reporte)

- [ ] **Step 4: Ejecutar todas las pruebas**

Run: `python -m pytest -q`
Expected: todas pasan

- [ ] **Step 5: Commit**

```bash
git add docs/fuentes docs/validacion CLAUDE.md
git commit -m "Validación de la fase 1: Maple y PUCE con diferencias en %"
```
