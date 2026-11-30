# Fase 3: búsqueda del círculo crítico. Plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Encontrar el círculo de menor FS para cada método. Se barre una grilla de centros y, en cada centro, una
serie de radios definidos por niveles de tangencia. Incluye una grilla propuesta automáticamente, un refinamiento
alrededor del mínimo, filtros contra círculos superficiales, avance con cancelación y el mapa de FS.

**Architecture:**
- `motor/busqueda.py` (nuevo) usa `analizar_circulo` de la fase 2.
- Antes se optimiza `discretizar` sin cambiar sus resultados, porque la búsqueda evalúa miles de círculos.
- Sigue siendo Python puro.

**Tech Stack:** Python 3.14 (biblioteca estándar), pytest. matplotlib solo en `docs/fuentes/`.

**Spec:** `docs/superpowers/specs/2026-11-28-programa-taludes-design.md`, sección 7.4 (búsqueda) y fase 3 de la
sección 12. Pendientes de la revisión de la fase 2: rendimiento y motivo de salida lateral.

## Global Constraints

- Todo texto visible en **español**; separador " - ", nunca " · ". El motor no importa Qt ni numpy.
- **Radios por tangencia** (decisión del planificador, como las "tangent lines" de SLOPE/W):
  - para cada centro, `R = yc − y_t`, con y_t en `pasos` niveles de tangencia repartidos entre `y_tangente_min` e
    `y_tangente_max` (ambos incluidos);
  - un rango absoluto de radios no sirve cuando los centros cambian de altura.
- El círculo crítico se reporta **por separado** para Fellenius y para Bishop.
- **Filtros:**
  - profundidad máxima de la masa ≥ `profundidad_min` (0.5 m por defecto), medida en vertical entre la superficie y
    la base en el punto medio de cada dovela;
  - peso total ≥ `peso_min` (0 por defecto).
- Bishop con `fs = None` (sin solución) no compite por el mínimo y se cuenta como descartado.
- **Rendimiento objetivo:** 20 × 20 centros × 20 radios = 8000 círculos sobre ACADS 1(c) (30 dovelas, ambos métodos)
  en **≤ 15 s** en esta máquina. Lo mide el script de la tarea 4; no es una prueba unitaria.
- Tolerancia de validación: **≤ 3 %** frente a Slide2.

## Review Focus

1. **Grilla donde ningún círculo es válido** (por ejemplo, centros bajo el terreno). Se espera un resultado con los
   críticos en None, `validos = 0` y los conteos de descarte por motivo. Nunca una excepción.
2. **Cancelación desde el callback de avance.** Se espera que la búsqueda pare y devuelva lo mejor encontrado hasta
   ese momento, con `cancelada = True`.
3. **Grilla de 1 × 1 centros o `pasos = 1`.** No debe haber divisiones por cero en el espaciado.
4. **Refinamiento que saldría del modelo.** La grilla fina se recorta al rango [x_min, x_max] del modelo.
5. **Círculo crítico distinto para cada método:** cada uno guarda su propio `AnalisisCirculo`, sin mezclarlos.

---

## Estructura de archivos

| Archivo | Responsabilidad |
|---|---|
| `taludes/motor/geometria.py` | `Polilinea` guarda `vertices_x` en caché (se calcula una vez) |
| `taludes/motor/dovelas.py` | menos evaluaciones por tramo; motivo "sale por el borde lateral del modelo" |
| `taludes/motor/busqueda.py` | `GrillaCentros`, `Tangencias`, `OpcionesBusqueda`, `ResultadoBusqueda`, `buscar()`, `grilla_propuesta()`, `circulo_por_punto()` |
| `tests/test_busqueda.py` | pruebas de la búsqueda |
| `docs/fuentes/validacion_fase3.py` | búsqueda propuesta + refinamiento en ACADS y Yamagami frente a Slide2, tiempos → `docs/validacion/fase3.md` |
| `docs/fuentes/dibujo_fase3.py` | PNG con el mapa de FS de la grilla y el círculo crítico → `docs/validacion/fase3_*.png` |

---

### Task 1: Rendimiento de la discretización y motivo de salida lateral

**Files:** Modify `taludes/motor/geometria.py`, `taludes/motor/dovelas.py`. Test: `tests/test_dovelas.py`.

- [ ] **Step 1: Prueba que falla** (motivo lateral):

```python
def test_circulo_que_sale_por_el_borde_lateral():
    # Corta y=10 en x=30.8 y saldría en x=45.2 > 40 (borde derecho); en x=40 el arco está en y=8.14 < 10
    d = discretizar(Modelo(Polilinea(SUP), (ARCILLA,), y_fondo=-20), Circulo(38.0, 22.0, 14.0))
    assert not d.valida and "borde lateral" in d.motivo
```

- [ ] **Step 2: Ejecutar.** Expected: FAIL (hoy dice "solo toca el terreno en un punto").
- [ ] **Step 3: Implementar.**
  - **Motivo lateral:** antes de evaluar el caso de 1 corte, si el arco inferior en `x_min` o en `x_max` del modelo
    queda por debajo de la superficie, el motivo es "el círculo sale por el borde lateral del modelo".
  - **`Polilinea`:** calcula `vertices_x` una vez en `__post_init__` (con `object.__setattr__`) y `y_en` usa `bisect`.
  - **`discretizar`:** en cada subtramo, `limites(x)` se evalúa una vez por punto de Simpson (3 puntos) y estrato.
    Con esos valores se calculan área, momento en x y momento en y. Se eliminan las lambdas anidadas.
  - Los resultados numéricos no cambian.
- [ ] **Step 4: Ejecutar** `python -m pytest -q`. Expected: todas pasan; las 111 anteriores sin cambios.
- [ ] **Step 5: Medir.** Correr una vez, antes y después del cambio, `analizar_circulo(ACADS_1C["modelo"],
  Circulo(34, 43, 18.5))` 300 veces con `time.perf_counter`, y anotar ambos tiempos en el reporte final.
  Expected: al menos 1.5 veces más rápido.
- [ ] **Step 6: Commit** `Motor: discretización más rápida y motivo de salida lateral`.

---

### Task 2: Búsqueda en una grilla

**Files:** Create `taludes/motor/busqueda.py`. Modify `taludes/motor/__init__.py`. Test: `tests/test_busqueda.py`.

**Interfaces:**
- Consumes: `analizar_circulo`, `AnalisisCirculo`, `Circulo`, `Modelo` (fase 2).
- Produces:
  ```python
  @dataclass(frozen=True)
  class GrillaCentros:  x_min: float; x_max: float; y_min: float; y_max: float; nx: int; ny: int
      # x_min <= x_max, y_min <= y_max, nx, ny >= 1; con nx = 1 se usa x_min (igual para ny). centros() -> list[(x, y)]
  @dataclass(frozen=True)
  class Tangencias:     y_min: float; y_max: float; pasos: int
      # y_min <= y_max, pasos >= 1; niveles() -> list[float]; con pasos = 1 se usa y_min
  @dataclass(frozen=True)
  class OpcionesBusqueda:
      n_dovelas: int = 30; kh: float = 0.0; kv: float = 0.0; variante: str = "clasica"
      profundidad_min: float = 0.5; peso_min: float = 0.0; refinar: bool = True
  @dataclass(frozen=True)
  class FsCentro:       xc: float; yc: float; fs_fellenius: float | None; fs_bishop: float | None   # mínimo por centro
  @dataclass(frozen=True)
  class ResultadoBusqueda:
      critico_fellenius: AnalisisCirculo | None
      critico_bishop: AnalisisCirculo | None
      mapa: tuple[FsCentro, ...]          # de la grilla principal (no la refinada)
      evaluados: int
      validos: int
      descartados: dict[str, int]         # motivo -> cantidad ("muy superficial", "peso menor al mínimo",
                                          # "Bishop sin solución", y los motivos de discretizar)
      cancelada: bool
  def buscar(modelo: Modelo, grilla: GrillaCentros, tangencias: Tangencias,
             opciones: OpcionesBusqueda = OpcionesBusqueda(),
             progreso: Callable[[float], bool] | None = None) -> ResultadoBusqueda
  ```
  - `progreso(fraccion)` se llama al terminar cada centro, con una fracción en [0, 1]. Si devuelve False, se cancela.
  - Los niveles con `y_t ≥ yc` se saltan sin contarse.
  - **Refinamiento** (si `refinar=True` y hay crítico):
    - para cada método, una segunda grilla de nx × ny centrada en el centro crítico, con medio paso de la grilla
      original hacia cada lado (o ±0.5 m si la grilla tiene un solo punto), recortada al rango x del modelo;
    - niveles de tangencia en ±medio paso alrededor de la tangencia crítica, con los mismos `pasos`;
    - el refinamiento no entra en el `mapa` ni en el avance;
    - se queda con el menor FS.

- [ ] **Step 1: Pruebas que fallan**

```python
# tests/test_busqueda.py
import pytest
from casos_geometria import ACADS_1A, ACADS_1C
from taludes.motor import Circulo, analizar_circulo
from taludes.motor.busqueda import GrillaCentros, OpcionesBusqueda, Tangencias, buscar

G = GrillaCentros(28, 40, 40, 52, 4, 4)
T = Tangencias(21, 27, 4)
SIN_REFINAR = OpcionesBusqueda(refinar=False)

def test_el_critico_es_el_minimo_de_la_fuerza_bruta():
    r = buscar(ACADS_1A["modelo"], G, T, SIN_REFINAR)
    fs = []
    for xc, yc in G.centros():
        for yt in T.niveles():
            a = analizar_circulo(ACADS_1A["modelo"], Circulo(xc, yc, yc - yt))
            if a.bishop is not None and a.bishop.fs is not None:
                fs.append(a.bishop.fs)
    assert r.critico_bishop.bishop.fs == pytest.approx(min(fs))
    assert r.evaluados == 16 * 4

def test_cada_metodo_guarda_su_propio_critico():
    r = buscar(ACADS_1C["modelo"], G, T, SIN_REFINAR)
    assert r.critico_fellenius.fellenius.fs == min(c.fs_fellenius for c in r.mapa if c.fs_fellenius is not None)
    assert r.critico_bishop.bishop.fs == min(c.fs_bishop for c in r.mapa if c.fs_bishop is not None)

def test_refinar_nunca_empeora():
    a = buscar(ACADS_1A["modelo"], G, T, SIN_REFINAR).critico_bishop.bishop.fs
    b = buscar(ACADS_1A["modelo"], G, T).critico_bishop.bishop.fs
    assert b <= a

def test_grilla_sin_circulos_validos():
    r = buscar(ACADS_1A["modelo"], GrillaCentros(25, 30, 10, 15, 3, 3), Tangencias(5, 9, 3))
    assert r.critico_bishop is None and r.critico_fellenius is None and r.validos == 0
    assert sum(r.descartados.values()) >= 1

def test_cancelar_devuelve_lo_mejor_hasta_ahi():
    llamadas = []
    def progreso(f):
        llamadas.append(f)
        return len(llamadas) < 3
    r = buscar(ACADS_1A["modelo"], G, T, SIN_REFINAR, progreso)
    assert r.cancelada and len(llamadas) == 3
    assert r.evaluados == 3 * 4

def test_grilla_de_un_punto_y_un_paso():
    g, t = GrillaCentros(34, 34, 46, 46, 1, 1), Tangencias(24, 24, 1)
    r = buscar(ACADS_1A["modelo"], g, t, SIN_REFINAR)
    assert r.evaluados == 1
    assert r.critico_bishop.circulo == Circulo(34, 46, 22)
    refinado = buscar(ACADS_1A["modelo"], g, t)
    assert refinado.critico_bishop.bishop.fs <= r.critico_bishop.bishop.fs

def test_filtro_de_profundidad():
    r = buscar(ACADS_1A["modelo"], G, T, OpcionesBusqueda(refinar=False, profundidad_min=50.0))
    assert r.validos == 0 and r.descartados.get("muy superficial", 0) > 0
```

- [ ] **Step 2: Ejecutar.** Expected: FAIL (`ModuleNotFoundError: taludes.motor.busqueda`).
- [ ] **Step 3: Implementar `buscar()`.** La profundidad se calcula con las dovelas y el círculo (y de la base en el
  punto medio = y_arco(xm)) y la superficie.
- [ ] **Step 4: Ejecutar** `python -m pytest -q`. Expected: todas pasan.
- [ ] **Step 5: Commit** `Motor: búsqueda del círculo crítico en una grilla de centros y tangencias`.

---

### Task 3: Grilla propuesta y círculo por un punto

**Files:** Modify `taludes/motor/busqueda.py`, `taludes/motor/__init__.py`. Test: `tests/test_busqueda.py`.

**Interfaces:**
- Produces:
  ```python
  def grilla_propuesta(modelo: Modelo) -> tuple[GrillaCentros, Tangencias]
  def circulo_por_punto(xc: float, yc: float, x: float, y: float) -> Circulo   # R = distancia; ValueError si es 0
  ```

**Regla de la grilla propuesta** (no queda determinada por la firma):
- **Datos del terreno:** `y_top` y `y_bot` son el máximo y el mínimo de la superficie. `L = x_max − x_min` y
  `H = max(y_top − y_bot, 0.1·L)`.
- **Zona del talud:** son los x donde la superficie está estrictamente entre `y_bot + 0.05H` e `y_top − 0.05H`,
  muestreando los vértices y 200 puntos uniformes. Su mínimo y su máximo son x_a y x_b. Si no hay ninguno (terreno
  plano), x_a = x_b = centro del modelo.
- **Centros:** `x ∈ [max(x_min, x_a − 0.5H), min(x_max, x_b + 0.5H)]`, `y ∈ [y_top + 0.2H, y_top + 1.5H]`, 15 × 15.
- **Tangencias:** desde `max(y_fondo + 0.01H, y_bot − H)` hasta `y_top − 0.1H`, en 15 pasos.

- [ ] **Step 1: Pruebas que fallan**

```python
from casos_geometria import YAMAGAMI
from taludes.motor.busqueda import circulo_por_punto, grilla_propuesta

@pytest.mark.parametrize("caso, slide", [(ACADS_1A, 0.987), (ACADS_1C, 1.405), (YAMAGAMI, 1.344)])
def test_grilla_propuesta_encuentra_el_critico(caso, slide):
    g, t = grilla_propuesta(caso["modelo"])
    r = buscar(caso["modelo"], g, t)
    assert r.critico_bishop.bishop.fs == pytest.approx(slide, rel=0.03)

def test_circulo_por_punto():
    assert circulo_por_punto(0, 0, 3, 4) == Circulo(0, 0, 5.0)
    with pytest.raises(ValueError):
        circulo_por_punto(1, 1, 1, 1)
```

- [ ] **Step 2: Ejecutar.** Expected: FAIL (`ImportError`).
- [ ] **Step 3: Implementar.**
- [ ] **Step 4: Ejecutar** `python -m pytest -q`. Expected: todas pasan. Las 3 búsquedas propuestas deben tardar unos
  pocos segundos en total. Si superan los 60 s, revisar el rendimiento antes de seguir.
- [ ] **Step 5: Commit** `Motor: grilla propuesta automáticamente y círculo por un punto`.

---

### Task 4: Validación y dibujos de la fase 3

**Files:** Create `docs/fuentes/validacion_fase3.py`, `docs/fuentes/dibujo_fase3.py`. Modify `CLAUDE.md`.

- [ ] **Step 1: `validacion_fase3.py`.**
  - Para ACADS 1(a), 1(c), 1(d) (kh = 0.15) y Yamagami-Ueta: `grilla_propuesta` + `buscar` con refinamiento.
  - Compara el mínimo de Bishop (y el de Fellenius en Yamagami-Ueta) con Slide2 y con el barrido de la fase 2
    (`docs/validacion/fase2.md`).
  - **Tiempos:** de cada búsqueda y de la prueba de rendimiento de 20 × 20 × 20 sobre ACADS 1(c) (límites
    28 a 48 × 36 a 56; tangencias 21 a 33).
  - Escribe `docs/validacion/fase3.md` y termina con código 1 si alguna diferencia supera el 3 % o la prueba de
    rendimiento pasa de 15 s.
- [ ] **Step 2: `dibujo_fase3.py`.** Un PNG por caso:
  - modelo con estratos, igual que en la fase 2;
  - puntos de la grilla coloreados por el FS mínimo de Bishop en ese centro, con barra de color;
  - círculo crítico y dovelas en #05B957;
  - título "Caso - FS Bishop = x.xxx".
- [ ] **Step 3: Ejecutar los dos scripts.** Expected: todas las diferencias ≤ 3 % y rendimiento ≤ 15 s. Mirar cada
  PNG con Read.
- [ ] **Step 4: Actualizar `CLAUDE.md`.** Comandos nuevos y fase 3 "lista para revisión del autor".
- [ ] **Step 5: Ejecutar** `python -m pytest -q`. Expected: todas pasan.
- [ ] **Step 6: Commit** `Validación de la fase 3: búsqueda frente a Slide2 y mapa de FS`.
