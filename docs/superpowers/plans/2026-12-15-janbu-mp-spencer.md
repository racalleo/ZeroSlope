# Janbu, Spencer y Morgenstern-Price

Rama **`janbu-mp` desde `main`**. Un solo subagente Sonnet, TDD, un commit por tarea (en español, con
`Co-Authored-By`), sin merge ni push. Reglas de CLAUDE.md: motor en Python puro, unidades MKS, nunca " · ", memoria
sin verde ni COTA CERO, pruebas sin tocar el perfil ni la configuración reales.

## Decisiones del autor
- Métodos: Fellenius, Bishop, Janbu (corregido), Spencer y Morgenstern-Price (semiseno).
- El usuario elige cuáles calcular; **el veredicto CUMPLE usa solo los elegidos** (todos deben cumplir en las dos
  condiciones). Al menos uno.
- Proyecto nuevo: Bishop y Morgenstern-Price. Un `.talud` antiguo (sin la clave) abre con Fellenius y Bishop, para
  que su resultado no cambie.

## Formulación
Claves: `fellenius`, `bishop`, `janbu`, `spencer`, `mp`. Dovelas ordenadas de la cabeza al pie (si
`dovelas[0].alfa < dovelas[-1].alfa`, invertir). α positivo si la base sube hacia la cresta; W' = W(1−kv) + Q;
b = Δl·cos α; mα = cos α + sin α·tan φ'/F; E positiva en compresión; E₀ = Eₙ = 0, X₀ = Xₙ = 0.

Para la dovela i (X_{i−1} en la cara de arriba, X_i en la de abajo):
- N_i = [W'_i + X_{i−1} − X_i − (c'Δl − uΔl·tan φ')·sin α / F] / mα
- S_i = [c'Δl + (N_i − uΔl)·tan φ'] / F
- E_i = E_{i−1} + N_i·sin α − S_i·cos α + kh·W_i
- X_i = λ·f(x_i)·E_i, con f = 1 (Spencer) o sin[π(x_i − x_cabeza)/(x_pie − x_cabeza)] (M-P); x por suma de b.
- Fm = Σ[c'Δl + (N − uΔl)tan φ'] / (Σ W'·sin α + Σ kh·W·d/R + M_ext/R)
- Ff = Σ[c'Δl + (N − uΔl)tan φ']·cos α / (Σ N·sin α + Σ kh·W)

Para un λ se itera F (con X de la iteración anterior, relajando si oscila) hasta que F y X convergen (tol 1e-5);
luego se busca λ tal que Fm(λ) = Ff(λ) (secante desde λ = 0 y 0.3; si falla, barrido y bisección en [−1.5, 1.5]).
Sin convergencia o con algún mα ≤ 0: **sin FS** y aviso; nunca un número dudoso. Avisos: tracción entre dovelas
(E < 0 apreciable), N' < 0, mα < 0.2.

**Janbu simplificado:** F = Ff con X = 0 en todas las dovelas. **Corregido:** FS = f0·F, con
f0 = 1 + b1·[d/L − 1.4·(d/L)²]; L = cuerda entre entrada y salida, d = máxima distancia perpendicular de la
superficie de falla a la cuerda (sacarlas de los extremos de las bases); b1 = 0.69 si todas las dovelas tienen φ' = 0,
0.31 si todas tienen c' = 0, 0.50 en los demás casos (incluye varios materiales distintos). Fuente de b1:
https://www.rocscience.com/help/slide2/documentation/slide-model/project-settings/methods/analysis-methods
Abrirla, comprobar b1 y la fórmula, y citar en `docs/bases_de_calculo.md` lo que realmente diga; si no coincide, parar
y reportarlo. Citar la formulación general en Fredlund y Krahn (1977) / Krahn (2002),
https://www.eoas.ubc.ca/courses/eosc433/lecture-material/Krahn-2002HardyAddress.pdf

## Validación (Rocscience, RS2 Slope Stability Verification Manual, Part 1, círculo crítico de Slide2)
https://www.rocscience.com/assets/verification-and-theory/RS2/RS2_SlopeStabilityVerification_Part1.pdf

| Caso (`tests/casos_geometria.py`) | Bishop | Spencer | GLE (= M-P semiseno) | Janbu corregido |
|---|---|---|---|---|
| ACADS 1(a) | 0.987 | 0.986 | 0.986 | 0.990 |
| ACADS 1(c) | 1.405 | 1.375 | 1.374 | 1.357 |
| ACADS 1(d), kh = 0.15 | 1.015 | 0.991 | 0.989 | 0.965 |

Con la búsqueda completa la diferencia debe ser <= 1.5 % (objetivo <= 1 %). **No ajustar el método ni la tolerancia
para que pase:** si algo no cumple, reportarlo con los números. Antes de usar la columna GLE, comprobar en la
documentación de Slide2 que su función por omisión es el semiseno. Yamagami-Ueta no publica estos tres métodos con
superficie circular: no se usa.

Pruebas de identidad (exactas, tol 1e-6): Fm(λ=0) = Bishop; Ff(λ=0) = Janbu sin corregir; con φ' = 0 en todo,
Spencer = M-P = Bishop = Fellenius; el FS no depende de si el talud cae a la izquierda o a la derecha (talud espejado);
equilibrio final Eₙ ≈ 0.

## Tareas
**T1. Motor `taludes/motor/gle.py`:** `janbu()`, `spencer()`, `morgenstern_price()`, con la firma de `bishop` y
devolviendo `ResultadoFS` (campos opcionales nuevos: `lam`, `f0`, `fs_sin_corregir`; en `FilaDovela`: `normal`, `E`,
`X`). `tests/test_gle.py` con las identidades.
**T2. Análisis y búsqueda:** registro único de métodos (clave, nombre) en el motor; `analizar_circulo(..., metodos=)`
calcula solo los elegidos (`resultado(metodo)`); `buscar` guarda un crítico y un mapa por método, refina cada crítico
distinto y emite `critico_en_borde` por método. Fellenius y Bishop solos deben dar **exactamente** los números de hoy.
`tests/test_validacion_gle.py` con la tabla (búsqueda completa).
**T3. Rendimiento:** medir la búsqueda por defecto (Bishop + M-P, dos condiciones) y con los cinco. Optimizar sin
cambiar resultados (reutilizar datos por dovela, arrancar λ y F desde el círculo anterior solo si el resultado no
depende del arranque). Objetivo: por defecto < 60 s. Si no se alcanza, **no usar atajos aproximados**: reportar los
tiempos.
**T4. Proyecto y cálculo:** `analisis["metodos"]` (validado, al menos uno, compatibilidad con archivos antiguos);
`calculo.py` verifica y avisa solo por los elegidos.
**T5. Interfaz:** casillas "Métodos" en el panel de Análisis (con una nota de que los rigurosos tardan más);
selectores, tarjetas, Resumen, mapa, círculo, explorador y veredicto del modo Resultados según los métodos elegidos.
Tabla de dovelas con N, E, X para Spencer y M-P (y λ en la cabecera); f0 para Janbu. Capturas revisadas con Read.
**T6. Memoria y figuras:** teoría, resultados, figuras, tablas de dovelas, limitaciones, notación y referencias solo de
los métodos calculados; quitar los textos que dicen "Fellenius y Bishop" fijos; veredicto sobre los elegidos. Revisar
con Read las páginas de un PDF con los cinco métodos.
**T7. Validación y documentos:** `docs/bases_de_calculo.md`; script y `docs/validacion/metodos_rigurosos.md` con las
diferencias en %; autoprueba con los tres métodos en ACADS 1(c); PDF de validación, manual y memoria de ejemplo
(`generar_ayuda.py`); `CLAUDE.md` (fila nueva "Lista para revisión", mapa del motor, número de pruebas, quitar "Janbu
y Morgenstern-Price" de pendientes).

## Fuera de alcance
Superficies no circulares, otras funciones entre dovelas, grieta de tracción, refuerzos, instalador. Dudas: lo más
simple, anotado como "ruling".

## Review Focus
Resultados de Fellenius y Bishop idénticos a `main`; nunca un FS sin convergencia; el veredicto y la memoria usan solo
los métodos elegidos; archivos antiguos intactos; diferencias frente a Slide2 reportadas sin maquillar.
