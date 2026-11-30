# Fase 2: geometría y discretización. Plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A partir de un modelo de talud (superficie, contactos entre estratos, materiales, nivel freático, cargas)
y un círculo, generar las dovelas automáticamente y calcular el FS con los métodos de la fase 1.

**Architecture:**
- `motor/geometria.py`: polilíneas y funciones lineales (intersecciones, recortes).
- `motor/modelo.py`: se amplía con `Material`, `CargaPuntual`, `CargaDistribuida`, `Circulo` y `Modelo`. `Dovela` gana
  el campo `Q` (carga externa, que no recibe fuerza sísmica).
- `motor/dovelas.py`: `discretizar()` corta el círculo en dovelas con áreas exactas, recortando por tramos lineales.
- `motor/analisis.py`: une la discretización y los métodos.

Sigue siendo Python puro.

**Tech Stack:** Python 3.14 (biblioteca estándar), pytest. matplotlib solo en los scripts de `docs/fuentes/`.

**Spec:** `docs/superpowers/specs/2026-11-28-programa-taludes-design.md`. Secciones 7.1 (modelo de contactos como
GEO5, revisado el 30/11/2026), 7.2 (discretización), 11 y 12 (fase 2).

## Global Constraints

- Todo texto visible en **español**. Separador " - ", nunca " · ".
- Unidades MKS en la API: m, tonf/m, tonf/m³, tonf/m², grados; `gamma_w` vale 1.0 por defecto. Los casos ACADS están
  en kN y usan `gamma_w=9.81`; el FS es adimensional.
- El motor (`taludes/motor/`) **no importa Qt ni numpy**. matplotlib solo en `docs/fuentes/`.
- Los contactos se recortan a la superficie: `ĉ(x) = min(c(x), g(x))`. Pueden coincidir con la superficie o entre sí,
  pero no cruzarse.
- **30 dovelas** por defecto. Además se cortan en los vértices, en los cruces de líneas y en los extremos de las cargas.
- La base de cada dovela es la **cuerda** del arco entre sus dos bordes.
- Las cargas externas suman `Q` (con su `factor`, 1.0 por defecto) y **no** reciben fuerza sísmica.
- Tolerancias:
  - ≤ 0.1 % frente a las soluciones analíticas, con 400 dovelas;
  - ≤ 3 % frente a Slide2 en el barrido ACADS, porque la discretización y la búsqueda son distintas.
- Un círculo inválido **nunca** produce un FS: la discretización devuelve `valida=False` y un `motivo` en español.

## Review Focus

1. **Círculo que corta la superficie más de dos veces**, por ejemplo en un terreno ondulado. Se espera `valida=False`
   con el motivo "corta el terreno más de dos veces", no una masa mal formada.
2. **Círculo que pasa por debajo del fondo del modelo.** Se espera `valida=False` con el motivo "sale por el fondo".
3. **Contactos que se cruzan, o con x distinta de la superficie en los bordes.** Se espera un `ValueError` al crear el
   `Modelo`, que diga qué contacto falla.
4. **Nivel freático por encima del terreno** (agua sobre el pie). En la v1 se recorta a la superficie: `u` se calcula
   con `min(nf, g)` y no se agrega el peso del agua. Lo prueba la tarea 3.
5. **Carga puntual justo en el borde entre dos dovelas.** Se espera que se cuente **una sola vez**, en la dovela de la
   derecha; en el borde derecho de la masa, en la última dovela.

Cada punto tiene su prueba en la tarea que lo implementa.

---

## Estructura de archivos

| Archivo | Responsabilidad |
|---|---|
| `taludes/motor/geometria.py` | `Polilinea`, `Recta` (función lineal en un tramo), intersecciones |
| `taludes/motor/modelo.py` | + `Material`, `CargaPuntual`, `CargaDistribuida`, `Circulo`, `Modelo`; `Dovela.Q` |
| `taludes/motor/metodos.py` | usa `W·(1−kv) + Q` en los términos de peso; el sismo sigue con `kh·W` |
| `taludes/motor/dovelas.py` | `Discretizacion`, `discretizar()` |
| `taludes/motor/analisis.py` | `AnalisisCirculo`, `analizar_circulo()` |
| `tests/casos_geometria.py` | modelos ACADS 1(a), 1(c), 1(d) y Yamagami-Ueta, con los valores de Slide2 |
| `tests/test_geometria.py`, `tests/test_modelo_talud.py`, `tests/test_dovelas.py`, `tests/test_analisis.py` | pruebas |
| `docs/fuentes/dibujo_fase2.py` | PNG del modelo, el círculo y las dovelas, para la revisión del autor |
| `docs/fuentes/validacion_fase2.py` | barrido grueso de círculos frente a Slide2 → `docs/validacion/fase2.md` |

---

### Task 1: Carga externa `Q` en la dovela

**Files:**
- Modify: `taludes/motor/modelo.py` (campo `Q`), `taludes/motor/metodos.py`
- Test: `tests/test_carga_externa.py`

**Interfaces:**
- Produces: `Dovela(..., Q: float = 0.0)`, con Q en tonf/m, ≥ 0 y finito. Va **después de `d` y antes de `dl`**, para
  no romper las llamadas posicionales existentes. En los dos métodos, el peso efectivo pasa a ser
  `w = W·(1 − kv) + Q`; el sismo sigue siendo `kh·W·d/R`.

- [ ] **Step 1: Pruebas que fallan**

```python
# tests/test_carga_externa.py
import pytest
from taludes.motor import Dovela, bishop, fellenius

BASE = [Dovela(b=2, alfa=-10, W=20, c=2, phi=25, u=1, d=8), Dovela(b=2, alfa=25, W=40, c=2, phi=25, u=1, d=7)]

def con(Q, W_extra=0.0):
    return [Dovela(b=d.b, alfa=d.alfa, W=d.W + (W_extra if i == 1 else 0), c=d.c, phi=d.phi, u=d.u, d=d.d,
                   Q=(Q if i == 1 else 0.0)) for i, d in enumerate(BASE)]

@pytest.mark.parametrize("metodo", [fellenius, bishop])
def test_sin_sismo_Q_equivale_a_mas_peso(metodo):
    assert metodo(con(Q=15), 10.0).fs == pytest.approx(metodo(con(Q=0, W_extra=15), 10.0).fs, rel=1e-9)

@pytest.mark.parametrize("metodo", [fellenius, bishop])
def test_con_sismo_Q_no_recibe_fuerza_sismica(metodo):
    r_q = metodo(con(Q=15), 10.0, kh=0.2)
    r_w = metodo(con(Q=0, W_extra=15), 10.0, kh=0.2)
    assert r_q.fs > r_w.fs                                    # menos momento sísmico
    assert sum(f.sismo for f in r_q.filas) == pytest.approx(0.2 * (20 * 8 + 40 * 7) / 10.0)

@pytest.mark.parametrize("valor", [-1.0, float("nan"), float("inf")])
def test_Q_invalida(valor):
    with pytest.raises(ValueError, match="Q"):
        Dovela(b=1, alfa=0, W=1, c=0, phi=0, Q=valor)
```

- [ ] **Step 2: Ejecutar** `python -m pytest tests/test_carga_externa.py -q`. Expected: FAIL (`unexpected keyword 'Q'`).
- [ ] **Step 3: Implementar.** Agregar `Q` con su validación (finito y ≥ 0). En `fellenius` y `bishop`,
  `w = dv.W * (1.0 - kv) + dv.Q`.
- [ ] **Step 4: Ejecutar** `python -m pytest -q`. Expected: todas pasan, incluidas las 73 de la fase 1.
- [ ] **Step 5: Commit** `Motor: carga externa Q en la dovela, sin fuerza sísmica`.

---

### Task 2: Polilíneas y modelo del talud

**Files:**
- Create: `taludes/motor/geometria.py`
- Modify: `taludes/motor/modelo.py`, `taludes/motor/__init__.py`
- Test: `tests/test_geometria.py`, `tests/test_modelo_talud.py`, `tests/casos_geometria.py`

**Interfaces:**
- Produces:
  ```python
  # geometria.py
  @dataclass(frozen=True)
  class Polilinea:
      puntos: tuple[tuple[float, float], ...]   # >= 2 puntos, x estrictamente creciente, finitos
      x_min, x_max (propiedades); y_en(x) -> float   # interpolación lineal; ValueError fuera de [x_min, x_max]
      vertices_x() -> tuple[float, ...]
  def cruces(p: Polilinea, q: Polilinea, x0: float, x1: float) -> list[float]  # x donde p − q cambia de signo en (x0, x1)
  def cortes_circulo(p: Polilinea, xc: float, yc: float, R: float) -> list[tuple[float, float]]
      # puntos (x, y) donde el círculo completo corta la polilínea, ordenados por x; sin duplicados en vértices
      # (tolerancia 1e-9)

  # modelo.py
  @dataclass(frozen=True)
  class Material:
      nombre: str; gamma_nat: float; gamma_sat: float; c: float; phi: float   # γ > 0, c >= 0, 0 <= phi < 90

  @dataclass(frozen=True)
  class CargaPuntual:      x: float; P: float; factor: float = 1.0              # P >= 0 (tonf/m), hacia abajo
  @dataclass(frozen=True)
  class CargaDistribuida:  x_ini: float; x_fin: float; q: float; factor: float = 1.0   # x_ini < x_fin, q >= 0

  @dataclass(frozen=True)
  class Circulo:           xc: float; yc: float; R: float                       # R > 0

  @dataclass(frozen=True)
  class Modelo:
      superficie: Polilinea
      materiales: tuple[Material, ...]               # len = len(contactos) + 1, de arriba hacia abajo
      y_fondo: float
      contactos: tuple[Polilinea, ...] = ()          # de arriba hacia abajo
      nivel_freatico: Polilinea | None = None
      cargas_puntuales: tuple[CargaPuntual, ...] = ()
      cargas_distribuidas: tuple[CargaDistribuida, ...] = ()
      gamma_w: float = 1.0
      def contacto_recortado(self, i: int, x: float) -> float   # min(contactos[i].y_en(x), superficie.y_en(x))
  ```
  Validaciones de `Modelo` (`ValueError` en español, que nombra el elemento):
  - número de materiales igual a contactos + 1;
  - cada contacto y el nivel freático con el mismo x_min y x_max que la superficie (tolerancia 1e-9);
  - contactos recortados en orden (ĉ_i ≥ ĉ_{i+1} − 1e-9), revisado en la unión de vértices y cruces;
  - `y_fondo` menor que todos los puntos de la superficie y de los contactos recortados;
  - cargas dentro de [x_min, x_max].

  `tests/casos_geometria.py` exporta `ACADS_1A`, `ACADS_1C`, `ACADS_1D` y `YAMAGAMI`. Cada uno es un dict con
  `modelo`, `kh` y los FS de referencia, con estos datos (coordenadas en m; c en kPa; γ en kN/m³; `gamma_w=9.81`):

  | Caso | Geometría | Materiales y referencias |
  |---|---|---|
  | **ACADS_1A** | superficie (20,25) (30,25) (50,35) (70,35); fondo 20 | c 3.0, φ 19.6, γ 20.0 (nat = sat). Slide2 Bishop **0.987**; referee 1.00 |
  | **ACADS_1C** | superficie (20,25) (30,25) (50,35) (70,35); contacto A (20,25) (30,25) (40,27) (50,29) (54,31) (70,31); contacto B (20,25) (30,25) (40,27) (52,24) (70,24); fondo 20 | suelo 1: c 0, φ 38; suelo 2: c 5.3, φ 23; suelo 3: c 7.2, φ 20; γ 19.5 en todos. Slide2 Bishop **1.405**; referee 1.39 |
  | **ACADS_1D** | igual que 1C, con `kh=0.15` | Slide2 Bishop **1.015**; referee 1.00 |
  | **YAMAGAMI** | superficie (0,5) (5,5) (15,10) (25,10); fondo 0 | c 9.8, φ 10, γ 17.64. Slide2: Bishop **1.344**, Ordinary **1.278**. Yamagami-Ueta: 1.348 / 1.282 |

  Fuente: Rocscience, *RS2 Slope Stability Verification Manual, Part 1*, problemas #1, #3, #4 y #17.

- [ ] **Step 1: Pruebas que fallan**

```python
# tests/test_geometria.py
import pytest
from taludes.motor.geometria import Polilinea, cortes_circulo, cruces

def test_interpolacion_y_rango():
    p = Polilinea(((0, 0), (10, 10), (20, 10)))
    assert p.y_en(5) == 5 and p.y_en(15) == 10
    with pytest.raises(ValueError):
        p.y_en(21)

@pytest.mark.parametrize("puntos", [((0, 0),), ((0, 0), (0, 1)), ((5, 0), (1, 1)), ((0, 0), (1, float("nan")))])
def test_polilinea_invalida(puntos):
    with pytest.raises(ValueError):
        Polilinea(puntos)

def test_cruces_entre_polilineas():
    a = Polilinea(((0, 0), (10, 10)))
    b = Polilinea(((0, 5), (10, 5)))
    assert cruces(a, b, 0, 10) == pytest.approx([5.0])

def test_cortes_circulo_con_talud():
    p = Polilinea(((0, 0), (10, 0), (20, 10), (40, 10)))
    pts = cortes_circulo(p, 12.0, 22.0, 20.0)
    assert pts == [pytest.approx((12.0, 2.0)), pytest.approx((28.0, 10.0))]

def test_cortes_en_un_valle_son_cuatro():
    p = Polilinea(((0, 10), (10, 10), (15, 3), (20, 10), (40, 10)))
    assert [round(x, 4) for x, _ in cortes_circulo(p, 15.0, 12.0, 7.0)] == [8.2918, 13.4468, 16.5532, 21.7082]
```

```python
# tests/test_modelo_talud.py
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
```

- [ ] **Step 2: Ejecutar** `python -m pytest tests/test_geometria.py tests/test_modelo_talud.py -q`. Expected: FAIL
  (`ModuleNotFoundError: taludes.motor.geometria`).
- [ ] **Step 3: Implementar.**
  - `geometria.py`: `cortes_circulo` resuelve la cuadrática de cada segmento (parámetro t en [0, 1]) y elimina los
    puntos repetidos en los vértices.
  - `modelo.py`: las clases nuevas con sus validaciones, reexportadas en `taludes/motor/__init__.py`.
  - `casos_geometria.py`: los 4 casos de la tabla.
- [ ] **Step 4: Ejecutar** `python -m pytest -q`. Expected: todas pasan.
- [ ] **Step 5: Commit** `Motor: polilíneas y modelo del talud con contactos tipo GEO5`.

---

### Task 3: Discretización del círculo en dovelas

**Files:**
- Create: `taludes/motor/dovelas.py`
- Modify: `taludes/motor/__init__.py`
- Test: `tests/test_dovelas.py`

**Interfaces:**
- Consumes: `Modelo`, `Circulo`, `Polilinea`, `cruces`, `cortes_circulo` (Task 2); `Dovela` con `Q` (Task 1).
- Produces:
  ```python
  @dataclass(frozen=True)
  class Discretizacion:
      valida: bool
      motivo: str                       # "" si es válida
      dovelas: tuple[Dovela, ...]       # vacía si no es válida
      x_entrada: float | None
      x_salida: float | None
      sentido: int                      # +1: la masa queda a la derecha del centro (talud que baja hacia la izquierda); -1 al revés
      bordes: tuple[float, ...]         # x de los bordes de las dovelas (para dibujar)

  def discretizar(modelo: Modelo, circulo: Circulo, n: int = 30) -> Discretizacion
  ```

**Algoritmo.** La firma no lo determina. Es el siguiente:

1. **Cortes con la superficie.** `cortes_circulo(superficie, ...)`. Se requieren exactamente 2 puntos, si no:
   - 0 puntos: motivo "el círculo no corta el terreno";
   - más de 2: "el círculo corta el terreno más de dos veces";
   - algún punto con y > yc: "el círculo corta el terreno por encima de su centro".

   Si el arco inferior `y_arco(x) = yc − √(R² − (x−xc)²)` en el punto medio queda sobre la superficie: "el arco queda
   por encima del terreno". Si el punto más bajo del arco en [x_e, x_s] está por debajo de `y_fondo`: "el círculo sale
   por el fondo del modelo".
2. **Bordes de las dovelas.** Son la unión de:
   - n divisiones iguales de [x_e, x_s];
   - los vértices de la superficie, los contactos y el nivel freático que caen en (x_e, x_s);
   - los x donde el arco corta cada contacto y el nivel freático (`cortes_circulo`);
   - los cruces de cada contacto y del nivel freático con la superficie, y del nivel freático con cada contacto
     (`cruces`);
   - x_ini y x_fin de las cargas distribuidas que caen dentro.

   Se unen los bordes a menos de `1e-6·(x_s − x_e)`. Así, dentro de cada dovela todas las líneas son rectas y no se
   cruzan entre sí.
3. **Base de cada dovela [x0, x1].** Cuerda entre `(x0, y_arco(x0))` y `(x1, y_arco(x1))`. Pendiente de la cuerda
   `θ = atan2(yb1 − yb0, x1 − x0)`.
4. **Áreas exactas por estrato.** Dentro de la dovela todas las funciones son lineales: superficie g, contactos
   recortados ĉ_i, nivel freático recortado n̂ = min(nf, g) y cuerda yb.
   - El estrato k (ĉ_0 = g; la base del último es la cuerda) ocupa el espesor
     `t_k(x) = max(0, ĉ_k(x) − max(ĉ_{k+1}(x), yb(x)))`.
   - Su parte saturada es `t_k,sat(x) = max(0, min(ĉ_k, n̂) − max(ĉ_{k+1}, yb))`.
   - Para integrar de forma exacta se toman como puntos de corte {x0, x1} ∪ los cruces dentro de (x0, x1) de cada par
     de esas funciones lineales. Entre dos cortes, el espesor es lineal y el trapecio es exacto. El momento
     ∫(y_sup² − y_inf²)/2 dx, que da el centroide en y, se integra con Simpson, que también es exacto.
   - `W = Σ_k (γ_nat,k · A_nat,k + γ_sat,k · A_sat,k)`. El centroide se pondera por peso: x_cg e y_cg.
5. **Base.** `xm = (x0+x1)/2`, `ym = (yb0+yb1)/2`.
   - Material: el primer estrato k, de arriba hacia abajo, con `ĉ_{k+1}(xm) ≤ ym + 1e-9`; si no hay ninguno, el último.
   - `u = γ_w · max(0, n̂(xm) − ym)`, o 0 si no hay nivel freático.
6. **Cargas.**
   - Carga puntual: se suma a la dovela con `x0 ≤ x < x1`; a la última si x = x_s.
   - Carga distribuida: `q·factor` por la longitud solapada con [x0, x1].
   - Las cargas fuera de [x_e, x_s] no entran.
7. **Sentido.** `s = +1` si `Σ W·(x_cg − xc) + Σ Q·(xm − xc) ≥ 0`; si no, −1. Con eso, `alfa = degrees(s·θ)` y
   `d = yc − y_cg`. Las dovelas se crean con `Dovela(b=x1−x0, alfa, W, c, phi, u, d, Q)` (`dl` = None).

- [ ] **Step 1: Pruebas que fallan**

```python
# tests/test_dovelas.py
import math
import pytest
from casos_geometria import ACADS_1C
from taludes.motor import Circulo, Material, Modelo, discretizar
from taludes.motor.geometria import Polilinea

def area_y_xcg_masa(sup_pts, xc, yc, R, x_e, x_s, n=20000):
    """Área y x del centroide de la masa deslizante con un polígono fino (shoelace): método independiente."""
    sup = Polilinea(sup_pts)
    xs = [x_e + (x_s - x_e) * i / n for i in range(n + 1)]
    arriba = [(x, sup.y_en(x)) for x in xs]
    abajo = [(x, yc - math.sqrt(max(R * R - (x - xc) ** 2, 0))) for x in reversed(xs)]
    pol = arriba + abajo
    a = cx = 0.0
    for (x1, y1), (x2, y2) in zip(pol, pol[1:] + pol[:1]):
        cr = x1 * y2 - x2 * y1
        a += cr
        cx += (x1 + x2) * cr
    return abs(a) / 2, cx / (3 * a)

SUP = ((0, 0), (10, 0), (20, 10), (40, 10))
ARCILLA = Material("arcilla", 2.0, 2.0, 3.0, 0.0)

def test_peso_total_igual_al_area_exacta():
    m = Modelo(Polilinea(SUP), (ARCILLA,), y_fondo=-20)
    circ = Circulo(8.0, 18.0, 19.0)
    d = discretizar(m, circ, n=400)
    assert d.valida
    area, _ = area_y_xcg_masa(SUP, 8.0, 18.0, 19.0, d.x_entrada, d.x_salida)
    assert sum(dv.W for dv in d.dovelas) == pytest.approx(2.0 * area, rel=1e-3)

def test_fs_phi_cero_igual_a_la_solucion_analitica():
    from taludes.motor import fellenius
    m = Modelo(Polilinea(SUP), (ARCILLA,), y_fondo=-20)
    xc, yc, R = 8.0, 18.0, 19.0
    d = discretizar(m, Circulo(xc, yc, R), n=400)
    area, xcg = area_y_xcg_masa(SUP, xc, yc, R, d.x_entrada, d.x_salida)
    ang = lambda x: math.atan2(x - xc, yc - (yc - math.sqrt(R * R - (x - xc) ** 2)))
    largo_arco = R * (ang(d.x_salida) - ang(d.x_entrada))
    fs_exacto = 3.0 * largo_arco * R / (2.0 * area * abs(xcg - xc))
    assert fellenius(d.dovelas, R).fs == pytest.approx(fs_exacto, rel=1e-3)

def test_estratos_horizontales_y_nivel_freatico():
    # Terreno plano en y=10; contacto en y=6; NF en y=8; círculo centro (0, 14), R=10 -> masa entre x=-9.165 y x=9.165
    sup = Polilinea(((-20, 10), (20, 10)))
    arriba = Material("arriba", 1.6, 1.9, 1.0, 30.0)
    abajo = Material("abajo", 1.7, 2.0, 2.0, 20.0)
    m = Modelo(sup, (arriba, abajo), y_fondo=-10, contactos=(Polilinea(((-20, 6), (20, 6))),),
               nivel_freatico=Polilinea(((-20, 8), (20, 8))))
    d = discretizar(m, Circulo(0.0, 14.0, 10.0), n=400)
    seg = lambda h: (lambda dd: 100 * math.acos(dd / 10) - dd * math.sqrt(100 - dd * dd))(14 - h)   # área bajo y=h
    esperado = 1.6 * (seg(10) - seg(8)) + 1.9 * (seg(8) - seg(6)) + 2.0 * seg(6)
    assert sum(dv.W for dv in d.dovelas) == pytest.approx(esperado, rel=1e-3)
    central = min(d.dovelas, key=lambda dv: abs(dv.alfa))
    assert (central.c, central.phi) == (2.0, 20.0)                   # base en y≈4, estrato de abajo
    assert central.u == pytest.approx(1.0 * (8 - 4), abs=0.01)

def test_nivel_freatico_sobre_el_terreno_se_recorta():
    sup = Polilinea(((-20, 10), (20, 10)))
    m = Modelo(sup, (ARCILLA,), y_fondo=-10, nivel_freatico=Polilinea(((-20, 12), (20, 12))))
    central = min(discretizar(m, Circulo(0.0, 14.0, 10.0)).dovelas, key=lambda dv: abs(dv.alfa))
    assert central.u == pytest.approx(10 - 4, abs=0.01)              # con min(nf, g) = 10, no 12

def point_in_polygon(x, y, pol):
    dentro = False
    for (x1, y1), (x2, y2) in zip(pol, pol[1:] + pol[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            dentro = not dentro
    return dentro

SUELO1 = [(30, 25), (50, 35), (70, 35), (70, 31), (54, 31), (50, 29), (40, 27)]
SUELO2 = [(40, 27), (50, 29), (54, 31), (70, 31), (70, 24), (52, 24)]

def test_acads_1c_material_de_la_base_segun_los_poligonos_del_manual():
    d = discretizar(ACADS_1C["modelo"], Circulo(38.0, 45.0, 21.0))
    assert d.valida
    for dv, x0, x1 in zip(d.dovelas, d.bordes, d.bordes[1:]):
        xm = (x0 + x1) / 2
        ym = 45.0 - math.sqrt(21.0 ** 2 - (x0 - 38) ** 2) / 2 - math.sqrt(21.0 ** 2 - (x1 - 38) ** 2) / 2
        if point_in_polygon(xm, ym + 1e-6, SUELO1):
            assert dv.c == 0.0
        elif point_in_polygon(xm, ym + 1e-6, SUELO2):
            assert dv.c == 5.3
        else:
            assert dv.c == 7.2

def test_circulo_que_no_corta_el_terreno():
    d = discretizar(Modelo(Polilinea(SUP), (ARCILLA,), y_fondo=-20), Circulo(8.0, 60.0, 5.0))
    assert not d.valida and "no corta" in d.motivo and d.dovelas == ()

def test_circulo_que_sale_por_el_fondo():
    # Mismo círculo válido de arriba (entrada 1.917, salida 25.234, punto más bajo y = -1), con fondo en -0.5
    d = discretizar(Modelo(Polilinea(SUP), (ARCILLA,), y_fondo=-0.5), Circulo(8.0, 18.0, 19.0))
    assert not d.valida and "fondo" in d.motivo and d.dovelas == ()

def test_terreno_ondulado_mas_de_dos_cortes():
    sup = Polilinea(((0, 10), (10, 10), (15, 3), (20, 10), (40, 10)))
    d = discretizar(Modelo(sup, (ARCILLA,), y_fondo=-20), Circulo(15.0, 12.0, 7.0))
    assert not d.valida and "más de dos veces" in d.motivo

def test_cargas_y_carga_en_el_borde_una_sola_vez():
    from taludes.motor import CargaDistribuida, CargaPuntual
    # La masa va de x=1.917 a x=25.234. La distribuida 20-24 crea un borde en x=24, donde está la puntual.
    m = Modelo(Polilinea(SUP), (ARCILLA,), y_fondo=-20,
               cargas_puntuales=(CargaPuntual(x=24.0, P=10.0, factor=1.5), CargaPuntual(x=30.0, P=99.0)),
               cargas_distribuidas=(CargaDistribuida(x_ini=20.0, x_fin=24.0, q=2.0),))
    d = discretizar(m, Circulo(8.0, 18.0, 19.0))
    assert any(abs(b - 24.0) < 1e-9 for b in d.bordes)
    assert sum(dv.Q for dv in d.dovelas) == pytest.approx(10.0 * 1.5 + 2.0 * 4.0)   # la de x=30 queda fuera
```

- [ ] **Step 2: Ejecutar** `python -m pytest tests/test_dovelas.py -q`. Expected: FAIL (`ImportError: discretizar`).
- [ ] **Step 3: Implementar `discretizar()`** en `taludes/motor/dovelas.py`, con el algoritmo de arriba.
- [ ] **Step 4: Ejecutar** `python -m pytest -q`. Expected: todas pasan.
- [ ] **Step 5: Commit** `Motor: discretización exacta del círculo en dovelas`.

---

### Task 4: Análisis de un círculo

**Files:**
- Create: `taludes/motor/analisis.py`
- Modify: `taludes/motor/__init__.py`
- Test: `tests/test_analisis.py`

**Interfaces:**
- Consumes: `discretizar` (Task 3); `fellenius`, `bishop` (fase 1).
- Produces:
  ```python
  @dataclass(frozen=True)
  class AnalisisCirculo:
      circulo: Circulo
      discretizacion: Discretizacion
      fellenius: ResultadoFS | None      # None si el círculo no es válido
      bishop: ResultadoFS | None

  def analizar_circulo(modelo: Modelo, circulo: Circulo, *, n: int = 30, kh: float = 0.0, kv: float = 0.0,
                       variante: str = "clasica") -> AnalisisCirculo
  ```

- [ ] **Step 1: Pruebas que fallan**

```python
# tests/test_analisis.py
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
```

(Círculos ya revisados al escribir el plan: (30, 45, 21) corta el terreno de ACADS en x = 23.60 y x = 47.84, y
(38, 45, 21) en x = 30.65 y x = 56.47. Los dos tienen su punto más bajo en y = 24, sobre el fondo en y = 20.)

- [ ] **Step 2: Ejecutar** `python -m pytest tests/test_analisis.py -q`. Expected: FAIL (`ImportError`).
- [ ] **Step 3: Implementar.** Si la discretización no es válida, los dos resultados son None. Si es válida, se
  llama a `fellenius(dovelas, R, variante=..., kh, kv)` y a `bishop(dovelas, R, kh, kv)`.
- [ ] **Step 4: Ejecutar** `python -m pytest -q`. Expected: todas pasan.
- [ ] **Step 5: Commit** `Motor: análisis de un círculo sobre el modelo`.

---

### Task 5: Dibujos y validación de la fase 2

**Files:**
- Create: `docs/fuentes/dibujo_fase2.py`, `docs/fuentes/validacion_fase2.py`
- Generated: `docs/validacion/fase2.md`, `docs/validacion/fase2_*.png`
- Modify: `CLAUDE.md` (comandos y estado de la fase 2)

**Interfaces:**
- Consumes: `analizar_circulo`, los casos de `tests/casos_geometria.py`.

- [ ] **Step 1: `dibujo_fase2.py`.** Genera un PNG por cada caso ACADS y Yamagami-Ueta, con el círculo de menor FS
  de Bishop del barrido (Step 2). Cada figura tiene:
  - estratos rellenos con colores distintos y leyenda (nombre, c', φ', γ);
  - superficie en negro, nivel freático en azul punteado;
  - círculo crítico y dovelas en el verde de marca **#05B957**;
  - título "Caso - FS Bishop = x.xxx";
  - ejes en m y escala igual.

  Usa matplotlib con el backend "Agg".
- [ ] **Step 2: `validacion_fase2.py`.** Hace un barrido grueso de círculos (no es la búsqueda de la fase 3):
  - **Centros:** grilla de 1 m en x ∈ [x_pie − 10, x_cresta + 10] e y ∈ [y_cresta + 1, y_cresta + 30].
  - **Radios:** tangentes a los niveles y_t = y_fondo + 0.5, ..., y_cresta − 0.5 cada 0.5 m, con R = yc − y_t.
  - **Por cada caso:** el menor FS de Bishop y el menor de Fellenius entre los círculos válidos, comparados con
    Slide2 (y con Yamagami-Ueta, solo como referencia).
  - **Salida:** escribe `docs/validacion/fase2.md` con la tabla
    `Caso | Método | FS Slide2 | FS programa | Diferencia (%) | Centro y radio`.
    Termina con código 1 si alguna diferencia supera el 3 %.
  - **Tiempo:** si tarda más de 5 minutos, usar centros cada 2 m y refinar con paso 0.25 m alrededor del mínimo.
- [ ] **Step 3: Ejecutar los dos scripts.** Expected: `fase2.md` con todas las diferencias ≤ 3 % y 4 PNG generados.
  Mirar cada PNG con la herramienta Read y confirmar que los estratos y el círculo se ven correctos.
- [ ] **Step 4: Actualizar `CLAUDE.md`.** Comandos nuevos y fase 2 "lista para revisión del autor".
- [ ] **Step 5: Ejecutar** `python -m pytest -q`. Expected: todas pasan.
- [ ] **Step 6: Commit** `Validación de la fase 2: dibujos y barrido ACADS frente a Slide2`.
