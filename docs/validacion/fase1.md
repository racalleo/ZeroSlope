# Validación de la fase 1: motor con dovelas dadas

Generado por `docs/fuentes/validacion_fase1.py`. Diferencia = (programa - referencia) / referencia · 100.
Criterio de aprobación: |diferencia| ≤ 0.5 % (mismas dovelas).

| Caso | Condición | Método | FS referencia | Fuente | FS programa | Diferencia (%) |
|---|---|---|---|---|---|---|
| Maple | Estático | Bishop simplificado | 1.776 | Maple Flow (ejemplo de 5 dovelas) | 1.7755 | +0.00 |
| Maple | Estático | Fellenius (clásica) | 1.676 | Cálculo propio con las fórmulas de las bases de cálculo | 1.6758 | +0.00 |
| Maple | Estático | Fellenius (Hvorslev) | 1.746 | Cálculo propio con las fórmulas de las bases de cálculo | 1.7463 | -0.00 |
| PUCE falla A | Estático | Fellenius (Hvorslev) | 2.03 | Informe PUCE, tablas 10 a 21 | 2.0275 | -0.12 |
| PUCE falla A | Estático | Bishop simplificado | 2.03 | Informe PUCE, tablas 10 a 21 | 2.0275 | -0.12 |
| PUCE falla A | Pseudo-estático | Fellenius (Hvorslev) | 0.91 | Informe PUCE, tablas 10 a 21 | 0.9097 | -0.04 |
| PUCE falla A | Pseudo-estático | Bishop simplificado | 0.91 | Informe PUCE, tablas 10 a 21 | 0.9097 | -0.04 |
| PUCE falla B | Estático | Fellenius (Hvorslev) | 1.99 | Informe PUCE, tablas 10 a 21 | 1.9947 | +0.23 |
| PUCE falla B | Estático | Bishop simplificado | 1.99 | Informe PUCE, tablas 10 a 21 | 1.9947 | +0.23 |
| PUCE falla B | Pseudo-estático | Fellenius (Hvorslev) | 0.93 | Informe PUCE, tablas 10 a 21 | 0.9312 | +0.13 |
| PUCE falla B | Pseudo-estático | Bishop simplificado | 0.93 | Informe PUCE, tablas 10 a 21 | 0.9312 | +0.13 |
| PUCE falla C | Estático | Fellenius (Hvorslev) | 2.9 | Informe PUCE, tablas 10 a 21 | 2.9004 | +0.01 |
| PUCE falla C | Estático | Bishop simplificado | 2.93 | Informe PUCE, tablas 10 a 21 | 2.9304 | +0.01 |
| PUCE falla C | Pseudo-estático | Fellenius (Hvorslev) | 1.16 | Informe PUCE, tablas 10 a 21 | 1.1633 | +0.28 |
| PUCE falla C | Pseudo-estático | Bishop simplificado | 1.17 | Informe PUCE, tablas 10 a 21 | 1.1677 | -0.20 |

Diferencia máxima: 0.28 %. Todas dentro del criterio.

## Notas

- Los datos de las dovelas (b, α, ΔL, W, c', φ', u, d) se tomaron de las tablas del informe de la PUCE.
- kh = 0.336 = 0.6 · Z 0.5 · Fa 1.12 (el informe lo muestra redondeado a 0.34; las fuerzas Fx de sus tablas corresponden a 0.336).
- La carga de la torre entra como M_n/R solo en el denominador, como en el informe (modo de dovelas dadas).
- El informe usa la variante de Fellenius con u·Δl·cos²α (Hvorslev). El programa usa por defecto la clásica u·Δl, más conservadora (falla C estática: 2.84 frente a 2.90).
- Las diferencias vienen del redondeo a 2 decimales de los FS y de los datos del informe.

## Referencia: GEO5 (tabla 22 del informe, no es criterio de aprobación)

El informe comparó su cálculo manual con GEO5, que usa otra discretización y otra búsqueda. Según el diseño, esa comparación no se usa como criterio en esta fase.

| Falla | Condición | Fellenius GEO5 | Bishop GEO5 |
|---|---|---|---|
| A | Estático | 2.06 | 2.06 |
| A | Pseudo-estático | 0.92 | 0.92 |
| B | Estático | 2.33 | 2.33 |
| B | Pseudo-estático | 0.99 | 0.99 |
| C | Estático | 2.90 | 2.92 |
| C | Pseudo-estático | 1.09 | 1.11 |
