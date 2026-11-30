# CLAUDE.md - Programa de estabilidad de taludes (COTA CERO INGENIERÍA)

Programa de escritorio para Windows que analiza la estabilidad de un talud desde cero (como GEO5 o Slide):
geometría dibujada, estratos, nivel freático, cargas, sismo pseudo-estático, búsqueda del círculo crítico,
Fellenius y Bishop simplificado, verificación normativa (NEC, NSR-10, CE.020, Personalizada) y memoria en PDF.
Se venderá a ingenieros latinoamericanos. Nombre comercial por definir (provisional: ZeroSlope). Hermano de ZeroBeam
(`..\Beam_Design_py`), del que hereda tecnología, marca y forma de trabajo.

- Diseño aprobado: `docs/superpowers/specs/2026-11-28-programa-taludes-design.md`
- Bases de cálculo y normas verificadas: `docs/bases_de_calculo.md`
- Planes por fase: `docs/superpowers/plans/`

## Cómo trabajar con el autor (obligatorio)
- **Responder siempre en español.**
- Trabaja **por fases**: se programa una fase, el autor la revisa y la aprueba antes de seguir. No adelantar fases.
- Unidades **MKS**: m, tonf (por metro de profundidad), tonf/m³, tonf/m², grados; γ_w = 1.0 tonf/m³.
- Marca COTA CERO: verde **#08FE75** con negro (bordes finos #05B957), títulos en negro, logo y derechos reservados.
  Nunca usar " · " como separador (usar " - "); el "·" de multiplicación en fórmulas sí se mantiene. Nada con aspecto
  de IA (azul marino, textos genéricos).
- Funciones nuevas como pestañas o sub-pestañas de una sola ventana, nunca ventanas nuevas.
- **Ningún valor normativo sin verificarlo en el documento oficial**; guardar la cita junto al valor.
- Validar todo contra casos publicados y reportar diferencias en %.
- El motor (`taludes/motor/`) es Python puro: no importa Qt ni numpy.

## Ejecutar
```
python -m pytest -q                       # pruebas
python docs/fuentes/validacion_fase1.py   # reporte de validación de la fase 1 -> docs/validacion/fase1.md
python docs/fuentes/validacion_fase3.py   # búsqueda del círculo crítico frente a Slide2 y rendimiento -> docs/validacion/fase3.md
python docs/fuentes/dibujo_fase3.py       # mapas de FS y círculo crítico -> docs/validacion/fase3_*.png
python docs/fuentes/validacion_fase2.py   # barrido ACADS y Yamagami-Ueta vs Slide2 -> docs/validacion/fase2.md (~2 min)
python docs/fuentes/dibujo_fase2.py       # PNG de modelo, círculo y dovelas -> docs/validacion/fase2_*.png (~2 min)
```

## Estado de las fases
| Fase | Contenido | Estado |
|---|---|---|
| 1 | Motor con dovelas dadas: Fellenius (clásica y Hvorslev), Bishop, sismo, momento externo | **Aprobada (30/11/2026)**, diferencia máxima 0.28 % |
| 2 | Geometría y discretización | **Aprobada (30/11/2026)**, diferencia máxima 0.46 % frente a Slide2 |
| 3 | Búsqueda del círculo crítico | **Aprobada (30/11/2026)**, diferencia máxima 0.70 % frente a Slide2, búsqueda completa ~2 s |
| 4 | Normas: NEC, NSR-10, CE.020, Personalizada (paquete `taludes/motor/normas/`) | **Lista para revisión del autor** |
| 5 | Interfaz: ventana, Proyecto, Geometría (dibujo + tabla), Materiales | Pendiente |
| 6 | Interfaz: Sismo, Análisis, Resultados | Pendiente |
| 7 | Memoria PDF | Pendiente |
| 8 | PDFs de validación + autoprueba | Pendiente |
| 9 | Instalador | Pendiente |
| 10 | Licencias, activación, protección, firma | Aplazable |

`Marco_Teorico/` está fuera de git: el informe de la PUCE contiene datos personales de sus autores.
