# Validación de la fase 8: ruta completa del programa frente a Slide2

Generado por `docs/fuentes/validacion_fase8.py`. Diferencia = (programa - referencia) / referencia · 100.
Criterio de aprobación: |diferencia| ≤ 3 % frente a Slide2 y ≤ 1 % frente a la búsqueda directa del motor (fase 3).
Fuente de los casos y de Slide2: Rocscience, RS2 Slope Stability Verification Manual, Part 1, problemas #1, #3, #4 y #17.

Camino: `Proyecto` y `calculo.ejecutar`, el mismo de la ventana y de la memoria. Norma Personalizada con kh y FS mínimos escritos a mano (kh = 0 para ACADS 1(a), ACADS 1(c) y Yamagami-Ueta; kh = 0.15 para ACADS 1(d)); los FS mínimos solo rotulan la verificación y no cambian el FS. Búsqueda con la grilla propuesta, refinamiento y 30 dovelas. Se toma la condición que corresponde a kh: estática si kh = 0 y pseudo-estática en ACADS 1(d).

## Comparación con Slide2

| Caso | Condición | Método | FS Slide2 | FS programa | Diferencia (%) | FS búsqueda directa (fase 3) | Diferencia (%) | Centro y radio | Cálculo completo (s) |
|---|---|---|---|---|---|---|---|---|---|
| ACADS 1(a) | Estático | Bishop simplificado | 0.987 | 0.994 | +0.70 | 0.994 | +0.00 | (31.5; 48.6), R = 23.5 | 2.1 |
| ACADS 1(c) | Estático | Bishop simplificado | 1.405 | 1.403 | -0.12 | 1.403 | +0.00 | (34.5; 42.6), R = 18.3 | 4.2 |
| ACADS 1(d) | Pseudo-estático (kh = 0.15) | Bishop simplificado | 1.015 | 1.016 | +0.13 | 1.016 | +0.00 | (35.5; 50.5), R = 26.4 | 4.1 |
| Yamagami-Ueta | Estático | Bishop simplificado | 1.344 | 1.345 | +0.08 | 1.345 | +0.00 | (8.5; 14.0), R = 9.7 | 1.9 |
| Yamagami-Ueta | Estático | Ordinario (Fellenius clásica) | 1.278 | 1.277 | -0.07 | 1.277 | +0.00 | (8.7; 13.0), R = 9.4 | 1.9 |

El tiempo es el de `calculo.ejecutar` completo: las dos pasadas (estática y pseudo-estática), con Fellenius y Bishop en cada círculo.

Diferencia máxima frente a Slide2: 0.70 %. Diferencia máxima frente a la búsqueda directa: 0.00 %.
