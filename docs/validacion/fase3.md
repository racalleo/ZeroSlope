# Validación de la fase 3: búsqueda del círculo crítico frente a Slide2

Generado por `docs/fuentes/validacion_fase3.py`. Diferencia = (programa - referencia) / referencia · 100.
Criterio de aprobación: |diferencia| ≤ 3 % frente a Slide2 y prueba de rendimiento en ≤ 15 s.
Fuente de los casos y de Slide2: Rocscience, RS2 Slope Stability Verification Manual, Part 1, problemas #1, #3, #4 y #17.

Búsqueda: `grilla_propuesta` (15 x 15 centros, 15 niveles de tangencia) más refinamiento, 30 dovelas, profundidad mínima 0.5 m.

## Comparación con Slide2

| Caso | Método | FS Slide2 | FS programa | Diferencia (%) | FS barrido fase 2 | Centro y radio | Tiempo (s) |
|---|---|---|---|---|---|---|---|
| ACADS 1(a) | Bishop simplificado | 0.987 | 0.993 | +0.61 | 0.986 | (31.5; 48.6), R = 23.6 | 4.0 |
| ACADS 1(c) | Bishop simplificado | 1.405 | 1.403 | -0.13 | 1.405 | (34.4; 42.8), R = 18.4 | 7.8 |
| ACADS 1(d) | Bishop simplificado | 1.015 | 1.016 | +0.08 | 1.015 | (35.6; 50.5), R = 26.5 | 8.0 |
| Yamagami-Ueta | Bishop simplificado | 1.344 | 1.344 | +0.00 | 1.350 | (8.6; 14.0), R = 9.7 | 4.8 |
| Yamagami-Ueta | Ordinario (Fellenius clásica) | 1.278 | 1.277 | -0.08 | 1.279 | (8.8; 13.1), R = 9.4 | 4.8 |

## Fellenius sin referencia de Slide2

| Caso | Método | FS programa | Centro y radio |
|---|---|---|---|
| ACADS 1(a) | Fellenius (clásica) | 0.943 | (31.9; 48.1), R = 23.2 |
| ACADS 1(c) | Fellenius (clásica) | 1.229 | (35.6; 39.1), R = 15.5 |
| ACADS 1(d) | Fellenius (clásica) | 0.943 | (35.6; 39.3), R = 15.8 |

## Rendimiento

ACADS 1(c) (30 dovelas, Fellenius y Bishop en cada círculo): centros 20 x 20 en x de 28 a 48 y en y de 36 a 56; 20 niveles de tangencia de 21 a 33; sin refinamiento.

| Círculos evaluados | Tiempo (s) | Límite (s) | ms por círculo |
|---|---|---|---|
| 8000 | 6.6 | 15 | 0.83 |

Diferencia máxima frente a Slide2: 0.61 %.
