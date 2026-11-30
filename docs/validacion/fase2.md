# Validación de la fase 2: discretización automática frente a Slide2

Generado por `docs/fuentes/validacion_fase2.py`. Diferencia = (programa - referencia) / referencia · 100.
Criterio de aprobación: |diferencia| ≤ 3 % frente a Slide2 (la discretización y la búsqueda son distintas).
Fuente de los casos y de Slide2: Rocscience, RS2 Slope Stability Verification Manual, Part 1, problemas #1, #3, #4 y #17.

Barrido grueso (no es la búsqueda de la fase 3): centros en grilla de 1 m en x desde x_pie - 10 hasta x_cresta + 10 y en y desde y_cresta + 1 hasta y_cresta + 30; radios tangentes a niveles cada 0.5 m entre y_fondo + 0.5 y y_cresta - 0.5; 30 dovelas.

## Comparación con Slide2

| Caso | Método | FS Slide2 | FS programa | Diferencia (%) | Centro y radio |
|---|---|---|---|---|---|
| ACADS 1(a) | Bishop simplificado | 0.987 | 0.986 | -0.12 | (30.0; 53.0), R = 28.0 |
| ACADS 1(c) | Bishop simplificado | 1.405 | 1.405 | +0.04 | (34.0; 43.0), R = 18.5 |
| ACADS 1(d) | Bishop simplificado | 1.015 | 1.015 | -0.04 | (34.0; 44.0), R = 19.5 |
| Yamagami-Ueta | Bishop simplificado | 1.344 | 1.350 | +0.46 | (9.0; 14.0), R = 10.0 |
| Yamagami-Ueta | Ordinario (Fellenius clásica) | 1.278 | 1.279 | +0.09 | (9.0; 13.0), R = 9.5 |

## Fellenius sin referencia de Slide2 y otras referencias (no son criterio de aprobación)

| Caso | Método | Referencia | FS referencia | FS programa | Diferencia (%) |
|---|---|---|---|---|---|
| ACADS 1(a) | Fellenius (clásica) | sin referencia | - | 0.944 | - |
| ACADS 1(a) | Bishop simplificado | Referee ACADS | 1.000 | 0.986 | -1.42 |
| ACADS 1(c) | Fellenius (clásica) | sin referencia | - | 1.231 | - |
| ACADS 1(c) | Bishop simplificado | Referee ACADS | 1.390 | 1.405 | +1.11 |
| ACADS 1(d) | Fellenius (clásica) | sin referencia | - | 0.945 | - |
| ACADS 1(d) | Bishop simplificado | Referee ACADS | 1.000 | 1.015 | +1.46 |
| Yamagami-Ueta | Bishop simplificado | Yamagami-Ueta | 1.348 | 1.350 | +0.16 |
| Yamagami-Ueta | Ordinario | Yamagami-Ueta | 1.282 | 1.279 | -0.23 |

Diferencia máxima frente a Slide2: 0.46 %.
