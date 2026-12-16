# Bases de cálculo — Estabilidad de taludes (Fellenius y Bishop simplificado)

Síntesis de las fuentes en `Marco_Teorico/`:

| Fuente | Aporte principal |
|---|---|
| `Rev0_Grupo_C-Proyecto_Final.pdf` (PUCE, Geotecnia, Proyecto #4) | Marco completo: Fellenius (Ec. C), Bishop (Ec. D), carga externa, análisis pseudo-estático NEC, FS mínimos NEC-SE-GC, 3 casos resueltos y validados con GEO5 |
| `WJARR-2023-0874.pdf` (Agbelele et al., 2023) | Fellenius con presión de poros `u·l`, sobrecarga y geotextil; caso con FS vs cohesión |
| `simplifiedbishopmethodforslopestability.pdf` (Maple Flow) | Bishop simplificado en forma de fuerza normal N, ejemplo numérico de 5 dovelas (FS = 1.776) |

---

## 1. Hipótesis generales

- Equilibrio límite, superficie de falla **circular** (centro `(Xc, Yc)`, radio `R`), análisis 2D por metro de profundidad.
- Criterio de Mohr-Coulomb en esfuerzos efectivos: `τ = c' + (σ − u)·tan φ'`.
- FS constante a lo largo de toda la superficie.
- `FS = M_resistente / M_actuante` (equilibrio de momentos respecto al centro del círculo).

## 2. Geometría de cada dovela *i*

| Símbolo | Significado |
|---|---|
| `b_i` | ancho horizontal |
| `α_i` | inclinación de la base (positivo si la base sube hacia la cresta; **negativo** del lado del pie, más allá de la vertical del centro) |
| `Δl_i = b_i / cos α_i` | longitud de la base |
| `W_i = Σ (A_estrato · γ_estrato)` | peso (γ_nat sobre el nivel freático, γ_sat bajo él) |
| `c'_i, φ'_i` | parámetros del estrato **donde cae la base** |
| `u_i = γ_w · h_w,i` | presión de poros en la base (`h_w` = promedio de alturas de agua en los bordes izq./der.) |
| `sin α_i = x_i / R` | `x_i` = distancia horizontal del centro de la dovela al centro del círculo |

## 3. Fellenius / método ordinario (1927)

Se desprecian por completo las fuerzas entre dovelas → `N_i = W_i cos α_i`.

**Variante A — Hvorslev/Turnbull (la usada en el informe PUCE, Ec. C):**

```
FS = Σ [ c'_i·Δl_i + (W_i cos α_i − u_i Δl_i cos² α_i) tan φ'_i ]
     ---------------------------------------------------------
                    Σ W_i sin α_i
```

**Variante B — clásica (la usada en WJARR 2023):**

```
FS = Σ [ c'_i·Δl_i + (W_i cos α_i − u_i Δl_i) tan φ'_i ]
     ----------------------------------------------------
                    Σ W_i sin α_i
```

La variante B es más conservadora (en el ejemplo de Maple: B = 1.676 vs A = 1.746). **El programa debería permitir elegir y mostrar cuál se usó.** Es explícito, no requiere iteración.

## 4. Bishop simplificado (1955)

Fuerzas entre dovelas horizontales (sin cortante entre dovelas); equilibrio vertical de cada dovela + equilibrio global de momentos.

```
       Σ [ ( c'_i·b_i + (W_i − u_i b_i) tan φ'_i ) / m_α,i ]
FS = ------------------------------------------------------
                    Σ W_i sin α_i

m_α,i = cos α_i + (sin α_i · tan φ'_i) / FS
```

(Nota: `c'·Δl·cos α = c'·b` y `u·Δl·cos α = u·b`, igual que la Ec. D del informe).

- **Iterativo**: suponer FS₀ (p. ej. el de Fellenius o 1.0), calcular `m_α`, obtener FS nuevo, repetir hasta `|FS_k+1 − FS_k| < tolerancia` (p. ej. 1e-4).
- Forma equivalente (Maple): `N = [W − (c'Δl sinα − uΔl sinα tanφ')/F] / [cosα + sinα tanφ'/F]`, `FS = Σ[c'Δl + (N − uΔl)tanφ'] / ΣW sinα`. **Verificado: ambas dan 1.7755 en el ejemplo Maple.**
- **Control numérico:** si `m_α < ~0.2` (dovelas con α muy negativo y φ' alto), el resultado no es fiable → advertir al usuario.
- Si `φ' = 0` → `m_α = cos α` y Bishop **coincide exactamente** con Fellenius (por eso en las fallas A y B del informe PUCE ambos dan 2.03 y 1.99).

## 4b. Janbu corregido, Spencer y Morgenstern-Price (verificado 15/12/2026)

Fuentes consultadas (documentos oficiales o publicados; el cuerpo se parafrasea):
- Rocscience, *Slide2 Documentation, Analysis Methods*:
  `https://www.rocscience.com/help/slide2/documentation/slide-model/project-settings/methods/analysis-methods`
- Rocscience, *RS2 / Slide2 Slope Stability Verification Manual, Part 1* (problemas #1 a #4, ACADS 1(a) a 1(d)).
- Krahn, J. (2003). *The 2001 R.M. Hardy Lecture: The limits of limit equilibrium analyses.* Can. Geotech. J. 40: 643-660
  (`https://www.eoas.ubc.ca/courses/eosc433/lecture-material/Krahn-2002HardyAddress.pdf`).
- Fredlund, D.G. y Krahn, J. (1977). *Comparison of slope stability methods of analysis.* Can. Geotech. J. 14.

**Janbu corregido.** La página de Rocscience dice que el FS corregido es el FS de Janbu simplificado multiplicado por un
factor de modificación `f0`, obtenido por Janbu de las curvas empíricas que comparan el método simplificado con el
generalizado en taludes homogéneos. La imagen de la ecuación de esa página dice:

```
f0 = 1.0 + b1 · [ d/L − 1.4 · (d/L)² ]
FS_Janbu corregido = f0 · FS_Janbu simplificado
```

con `L` la longitud de la cuerda de la superficie de falla (entrada a salida) y `d` la máxima distancia perpendicular de
la superficie a esa cuerda. El coeficiente `b1` depende del suelo: **0.69** solo con cohesión (φ = 0), **0.31** solo con
fricción (c = 0) y **0.50** con c y φ. La página indica 0.50 también para varios materiales y el programa lo aplica
así. Janbu simplificado satisface el equilibrio de fuerzas horizontales y supone cero el cortante entre dovelas.
Decisión del programa: `f0` se calcula con `d` medido sobre los vértices de la base de las dovelas (la cuerda del arco
de cada dovela) y Janbu ignora el momento de una carga externa M_externo, porque no plantea equilibrio de momentos.

**Formulación general (GLE) de Fredlund y Krahn.** Krahn (2003) resume que la formulación tiene dos factores de seguridad,
`Fm` por equilibrio de momentos y `Ff` por equilibrio de fuerzas horizontales, y que el cortante entre dovelas se
expresa como `X = λ · f(x) · E` (ecuación de Morgenstern y Price), con `E` la fuerza normal entre dovelas, `f(x)` una
función y `λ` la fracción usada de ella. Con `λ = 0` (sin cortante) `Fm` es Bishop simplificado y `Ff` es Janbu
simplificado. Spencer y Morgenstern-Price son el punto en que `Fm = Ff`: Spencer con `f(x)` constante y
Morgenstern-Price con una función general. Krahn muestra la función de semiseno como ejemplo (con λ = 0.43 y f = 0.83,
X = 0.43 · 0.83 · E).

**Función por omisión de Slide2.** La página de Rocscience dice que, por omisión, el método GLE usa la función de
semiseno entre dovelas (se puede cambiar). El manual de verificación dice que los problemas con GLE/Morgenstern-Price
se corrieron con la función de semiseno. El programa usa `f(x) = sin[π(x − x_cabeza)/(x_pie − x_cabeza)]` en la cara
del pie de cada dovela, con `f = 0` en la última para que `X_n = 0`; en Spencer `f = 1` con la misma condición en el
extremo. Se resuelve cada dovela en forma cerrada (mismas ecuaciones de N, E y X que iterar X, pero exacta) y se busca
`F` y `λ` con `Fm = Ff` por Newton conjunto con respaldo robusto (secante y barrido). Si no converge, no se informa un FS.

**Valores de Slide2 usados como referencia** (tabla del manual de verificación, Parte 1):

| Caso | Bishop simplificado | Spencer | GLE / Morgenstern-Price | Janbu corregido |
|---|---|---|---|---|
| ACADS 1(a) | 0.987 | 0.986 | 0.986 | 0.990 |
| ACADS 1(c) | 1.405 | 1.375 | 1.374 | 1.357 |
| ACADS 1(d) (kh = 0.15) | 1.015 | 0.991 | 0.989 | 0.965 |

Comparación del programa: `docs/validacion/metodos_rigurosos.md` (diferencia máxima 0.70 %).

## 5. Cargas externas en la corona

**Informe PUCE (carga puntual de torre):** se suma al denominador como momento respecto al centro dividido por R:

```
Denominador = Σ W_i sin α_i + M_n / R
```

Carga mayorada por LRFD: `P_u = 1.4·P_D` (35 t → 49 t).

**WJARR (carga distribuida Q):** se convierte a fuerza `Q·b_i` y se suma al peso de las dovelas cargadas. ⚠️ La fórmula impresa en el artículo `(W+Δσ)(cos α − u l) tan φ` tiene un error de paréntesis; la forma dimensionalmente correcta es `[(W_i + Q b_i) cos α_i − u_i Δl_i] tan φ'_i`.

**Recomendación para el programa:** tratar la sobrecarga distribuida sumándola al peso de la dovela (entra tanto en el numerador como en el denominador, que es lo más correcto) y la carga puntual como fuerza vertical en la dovela donde se aplica.

## 6. Análisis pseudo-estático (NEC-SE-GC / NEC-SE-DS 2015)

Fuerza sísmica horizontal en cada dovela (Kramer, 1996):

```
F_h,i = k_h · W_i          (F_v = k_v · W_i, normalmente se omite)
k_h   = 0.6 · a_max / g
a_max = Z · F_a            (Z: factor de zona; F_a: factor de sitio según tipo de suelo A–F)
```

Se agrega su momento al denominador (ambos métodos):

```
Denominador = Σ W_i sin α_i + M_n/R + Σ (F_h,i · d_i) / R
```

`d_i` = brazo vertical entre el centro del círculo y el centroide de la dovela. En Bishop, `m_α` no cambia (la fuerza horizontal no entra en el equilibrio vertical).

Ejemplo del informe: Santa Elena, Z = 0.50, suelo D → F_a = 1.12 → a_max = 0.56 g → **k_h = 0.34**.

## 7. Factores de seguridad mínimos (NEC-SE-GC 2015, tabla 5 — permanente > 6 meses)

| Condición | FS mínimo |
|---|---|
| Estático | 1.50 |
| Pseudo-estático | 1.05 |

FS < 1.0 → inestable; 1.0–FS_min → no cumple norma; ≥ FS_min → cumple.

## 7b. Otras normas (verificadas en el texto oficial, 28/11/2026)

### Colombia: NSR-10 Título H

Texto oficial: https://www.idrd.gov.co/sites/default/files/documentos/Construcciones/8titulo-h-nsr-100.pdf

**Tabla H.2.4-1, factores de seguridad básicos mínimos directos (F_SBM).** H.5.2.7 remite a esta tabla.

| Condición | Diseño | Construcción |
|---|---|---|
| Taludes, condición estática y agua subterránea normal | 1.50 | 1.25 |
| Taludes, condición seudoestática con agua subterránea normal y coeficiente sísmico de diseño | 1.05 | 1.00 (*) |

(*) En construcción, los parámetros sísmicos seudoestáticos son el 50 % de los de diseño. La misma tabla da F_SBUM (1.80 / 1.40 estático; en seudoestático "No se permite").

**H.5.2.5, sismo de diseño.**
- a_max es la aceleración del espectro de diseño para periodo cero (Cap. A.2), o la que fije una microzonificación aprobada.
- K_ST ≤ a_max. Los mínimos de K_ST/a_max salen de la **Tabla H.5.2-1**:

| Material | K_ST/a_max mínimo | Análisis de amplificación |
|---|---|---|
| Suelos, enrocados y macizos muy fracturados (RQD < 50 %) | 0.80 | Ninguno |
| Macizos rocosos (RQD > 50 %) | 1.00 | Ninguno |
| Todos los materiales térreos | 0.67 | Amplificación 1D en dos columnas y promediar |
| Todos los materiales térreos | 0.50 | Amplificación 2D |

**Otros requisitos.**
- H.5.2.4: presión de poros por red de flujo, nivel freático o r_u. Se prefieren los dos primeros.
- H.5.2.6: "método de cálculo de reconocida validez".

### Perú: CE.020 Estabilización de Suelos y Taludes (DS 017-2012-VIVIENDA)

Texto oficial: El Peruano, 9/11/2012, copia del ICG: https://cdn-web.construccion.org/normas/rne2012/rne2006/files/titulo2/05_CE/017-2012-CE020.pdf

- **Art. 7.1.1:** "El factor de seguridad mínimo del talud deberá ser 1.5 para solicitaciones estáticas y 1.25 para solicitaciones sísmicas."
- **Coeficiente sísmico:** la norma solo dice que el coeficiente para el análisis seudoestático "corresponderá a un sismo de 475 años de periodo de retorno". **No da una fórmula para kh.** En la práctica peruana se suele tomar una fracción del factor Z de la E.030, pero eso es criterio del profesional, no texto de la norma. Por eso el programa debe dejar que el usuario defina kh, con una ayuda opcional, y la memoria debe decir que fue criterio del ingeniero.
- No exige un método de análisis específico.

### Ecuador: NEC-SE-GC y NEC-SE-DS (verificadas 30/11/2026)

Textos oficiales, publicados por el Ministerio de Infraestructura y Transporte (el dominio de MIDUVI redirige a otro
ministerio):
- https://www.mit.gob.ec/wp-content/uploads/downloads/2026/03/4.-NEC-SE-GC-Geotecnia-y-Cimentaciones.pdf (edición MIDUVI, dic. 2014)
- https://www.mit.gob.ec/wp-content/uploads/downloads/2026/03/2.-NEC-SE-DS-Peligro-Sismico-Diseno-sismorresistente.pdf

**NEC-SE-GC, Tabla 4, factores de seguridad por corte mínimos.** Las cargas son nominales, sin mayorar.

| Condición | Diseño | Construcción |
|---|---|---|
| Taludes, condición estática y agua subterránea normal | 1.5 | 1.25 |
| Taludes, condición pseudo estática con agua subterránea normal y coeficiente sísmico de diseño | 1.05 | 1.00 (*) |

**NEC-SE-GC, Tabla 5, factores de seguridad indirectos mínimos, "Estabilidad general del sistema".**

| Duración | Estático | Pseudo estático |
|---|---|---|
| Permanente o de larga duración (> 6 meses) | 1.50 | 1.05 con sismo de diseño |
| Temporal o de corta duración (< 6 meses) | 1.30 | 1.00 con el 50 % del sismo de diseño |

La columna "Construcción" de la Tabla 5 (1.20) es para la etapa constructiva.

⚠️ **Diferencia entre tablas en condición temporal y estática:** la Tabla 4 da 1.25 y la Tabla 5 da 1.30. El programa usa
**1.30**, el valor más exigente. Así cumple las dos tablas, porque la nota (**) de la Tabla 4 dice que el FS no debe ser
inferior a los de esa tabla.

**Coeficiente sísmico (nota de la Tabla 4):** `kh = 0.6·(a_max)/g`, con `a_max = Z·Fa`.
- La norma pide además evaluar la deformación sísmica con Bray y Travasarou (2007). Eso queda fuera del alcance.

**NEC-SE-DS 3.1.1, Tabla 1:**

| Zona | I | II | III | IV | V | VI |
|---|---|---|---|---|---|---|
| Z | 0.15 | 0.25 | 0.30 | 0.35 | 0.40 | ≥ 0.50 |

El valor por población está en la Tabla 19 (sección 10.2).

**NEC-SE-DS 3.2.2, Tabla 3, Fa por tipo de perfil y zona:**

| Perfil | I (0.15) | II (0.25) | III (0.30) | IV (0.35) | V (0.40) | VI (≥0.5) |
|---|---|---|---|---|---|---|
| A | 0.9 | 0.9 | 0.9 | 0.9 | 0.9 | 0.9 |
| B | 1 | 1 | 1 | 1 | 1 | 1 |
| C | 1.4 | 1.3 | 1.25 | 1.23 | 1.2 | 1.18 |
| D | 1.6 | 1.4 | 1.3 | 1.25 | 1.2 | 1.12 |
| E | 1.8 | 1.4 | 1.25 | 1.1 | 1.0 | 0.85 |
| F | estudio especial (sección 10.5.4) | | | | | |

Comprobación: zona VI con suelo D da Z = 0.5 y Fa = 1.12, de donde **kh = 0.336**, igual que en el informe de la PUCE.

### Colombia: NSR-10 Título A (para a_max)

Texto oficial: https://www.idrd.gov.co/sites/default/files/documentos/Construcciones/titulo-a-nsr-100.pdf

- **a_max:** H.5.2.5 pide la aceleración del espectro de diseño para periodo cero. La figura A.2.6-1 da en T = 0 el valor
  `Sa = Aa·Fa·I`. Por lo tanto **a_max = Aa·Fa·I** y K_ST = (K_ST/a_max)·a_max, con la relación de la Tabla H.5.2-1.
- **Tabla A.2.4-3, Fa.** Según A.2.4.5.5 se interpola linealmente para Aa intermedios.

| Perfil | Aa ≤ 0.1 | 0.2 | 0.3 | 0.4 | Aa ≥ 0.5 |
|---|---|---|---|---|---|
| A | 0.8 | 0.8 | 0.8 | 0.8 | 0.8 |
| B | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| C | 1.2 | 1.2 | 1.1 | 1.0 | 1.0 |
| D | 1.6 | 1.4 | 1.2 | 1.1 | 1.0 |
| E | 2.5 | 1.7 | 1.2 | 0.9 | 0.9 |
| F | investigación particular (A.2.10) | | | | |

- **Tabla A.2.5-1, coeficiente de importancia I por grupo de uso:**

| Grupo | IV | III | II | I |
|---|---|---|---|---|
| I | 1.50 | 1.25 | 1.10 | 1.00 |

- **Aa:** se lee del mapa o de la lista de municipios del Apéndice A-4. El programa lo pide como número porque en
  Colombia no hay zonas con un valor fijo.

## 8. Casos de validación disponibles

| Caso | Datos | Resultado esperado |
|---|---|---|
| Maple Flow (5 dovelas, c=20 kPa, φ=30°, γ=20 kN/m³, con u) | completos en el PDF | Bishop **1.776** (verificado) |
| PUCE Falla A estática (R=42.5, centro 35/28, 11 dovelas) | tablas pág. 20 | Fellenius = Bishop = 2.03 (GEO5: 2.06) |
| PUCE Falla B estática | tablas pág. 21–22 | 1.99 (GEO5: 2.33) |
| PUCE Falla C estática (incluye estrato φ=40°) | tablas pág. 24–25 | Fellenius 2.90 / Bishop 2.93 |
| PUCE A / B / C pseudo-estático, k_h = 0.34 | tablas pág. 27–32 | 0.91 / 0.93 / 1.16–1.17 |
| WJARR (talud 71.57°, Q = 25 kPa, c = 4–20 kPa) | geometría parcial | Fellenius 0.534 → 1.086 |
| ACADS 1(a), 1(c), 1(d) (Slide2) | manual de verificación de Rocscience | Bishop, Spencer, GLE/M-P y Janbu corregido: ver 4b |

Los casos PUCE con datos por dovela sirven como **pruebas automáticas** del motor de cálculo.

## 9. Observaciones para el diseño del software

1. **Unidades**: el informe usa t/m³ y t/m²; Maple y WJARR usan kN. Elegir un sistema interno (kN, m, kPa) y convertir en entrada/salida.
2. **Convención de signos de α** clara: dovelas del lado del pie tienen α < 0 y su `W sin α` resta (estabiliza).
3. **Nivel 1 (motor):** cálculo de FS a partir de una tabla de dovelas ya definida (lo que hace el informe a mano).
4. **Nivel 2 (geometría):** generar las dovelas automáticamente a partir del perfil del talud, estratos, nivel freático y círculo (centro + radio).
5. **Nivel 3 (búsqueda):** grilla de centros/radios para encontrar el **círculo crítico** (FS mínimo), como hace GEO5.
6. Salidas: FS de cada método, tabla por dovela, verificación contra NEC, gráfico del talud con el círculo y las dovelas.

## 10. Pendientes de verificar

| Tema | Pendiente |
|---|---|
| CE.020 (Perú) | Ayuda de kh desde la E.030 (Perú) pendiente de verificar la norma |
