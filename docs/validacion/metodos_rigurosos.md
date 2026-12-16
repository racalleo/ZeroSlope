# Validación: Janbu corregido, Spencer y Morgenstern-Price frente a Slide2

Generado por `docs/fuentes/validacion_metodos_rigurosos.py`. Diferencia = (programa - Slide2) / Slide2 x 100.
Fuente de los valores de Slide2: Rocscience, RS2 Slope Stability Verification Manual, Part 1, problemas #1, #3 y #4 (ACADS 1(a), 1(c), 1(d)); tabla de resultados de Bishop, Spencer, GLE/Morgenstern-Price y Janbu corregido.

Camino: `Proyecto` y `calculo.ejecutar`, el mismo de la ventana y de la memoria, con los cinco métodos. Norma Personalizada con kh y FS mínimos a mano (kh = 0 en ACADS 1(a) y 1(c); kh = 0.15 en ACADS 1(d), condición pseudo-estática). Búsqueda con la grilla propuesta, refinamiento y 30 dovelas. Morgenstern-Price con la función de semiseno, la que usa Slide2 por omisión. No se ajustó ningún método ni tolerancia para acercarse a Slide2.

Criterio: |diferencia| <= 1.5 % (el objetivo del plan era 1 %). Fellenius no tiene referencia en esta tabla.

## Comparación con Slide2

| Caso | Método | FS Slide2 | FS programa | Diferencia (%) | lambda | f0 | Centro y radio crítico |
|---|---|---|---|---|---|---|---|
| ACADS 1(a) | Bishop simplificado | 0.987 | 0.9940 | +0.70 | - | - | (31.5; 48.6), R = 23.5 |
| ACADS 1(a) | Fellenius | - | 0.9449 | - | - | - | (32.0; 48.1), R = 23.1 |
| ACADS 1(a) | Janbu corregido | 0.990 | 0.9886 | -0.14 | - | 1.053 | (31.5; 48.6), R = 23.5 |
| ACADS 1(a) | Spencer | 0.986 | 0.9925 | +0.66 | 0.431 | - | (31.5; 48.6), R = 23.5 |
| ACADS 1(a) | Morgenstern-Price | 0.986 | 0.9925 | +0.66 | 0.530 | - | (31.5; 48.6), R = 23.5 |
| ACADS 1(c) | Bishop simplificado | 1.405 | 1.4033 | -0.12 | - | - | (34.5; 42.6), R = 18.3 |
| ACADS 1(c) | Fellenius | - | 1.2287 | - | - | - | (35.5; 39.3), R = 15.7 |
| ACADS 1(c) | Janbu corregido | 1.357 | 1.3560 | -0.08 | - | 1.076 | (35.5; 39.8), R = 16.0 |
| ACADS 1(c) | Spencer | 1.375 | 1.3731 | -0.14 | 0.381 | - | (34.5; 42.3), R = 18.0 |
| ACADS 1(c) | Morgenstern-Price | 1.374 | 1.3734 | -0.05 | 0.500 | - | (34.0; 43.0), R = 18.5 |
| ACADS 1(d) | Bishop simplificado | 1.015 | 1.0139 | -0.11 | - | - | (34.5; 43.7), R = 19.4 |
| ACADS 1(d) | Fellenius | - | 0.9435 | - | - | - | (35.5; 39.3), R = 15.7 |
| ACADS 1(d) | Janbu corregido | 0.965 | 0.9640 | -0.10 | - | 1.075 | (35.5; 40.2), R = 16.4 |
| ACADS 1(d) | Spencer | 0.991 | 0.9899 | -0.11 | 0.571 | - | (34.0; 44.0), R = 19.4 |
| ACADS 1(d) | Morgenstern-Price | 0.989 | 0.9872 | -0.18 | 0.726 | - | (34.0; 44.0), R = 19.4 |

Diferencia máxima frente a Slide2: 0.70 %.

## Tiempos de la búsqueda (una condición, grilla propuesta)

| Caso | Métodos | Círculos evaluados | Tiempo (s) |
|---|---|---|---|
| ACADS 1(a) | Bishop y Morgenstern-Price | 3500 | 3.8 |
| ACADS 1(a) | Los cinco métodos | 3500 | 6.1 |
| ACADS 1(c) | Bishop y Morgenstern-Price | 3500 | 4.3 |
| ACADS 1(c) | Los cinco métodos | 3750 | 7.8 |
| ACADS 1(d) | Bishop y Morgenstern-Price | 3625 | 5.0 |
| ACADS 1(d) | Los cinco métodos | 3875 | 11.9 |

El tiempo depende de la máquina y de su carga en ese momento; la comparación entre filas es la que interesa. Objetivo: menos de 60 s por condición con Bishop y Morgenstern-Price.
