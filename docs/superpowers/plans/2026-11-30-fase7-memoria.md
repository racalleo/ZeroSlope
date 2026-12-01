# Fase 7 - Memoria de cálculo en PDF (LaTeX + Tectonic)

Rama `fase7-memoria` (sale de `main`). Un solo subagente Sonnet la ejecuta con TDD y un commit por tarea (en español,
con la línea `Co-Authored-By`). Todo el texto del PDF y de la interfaz en español.

Reglas fijas: MKS, marca COTA CERO (verde #08FE75 con negro, #05B957 en bordes finos, nunca " · " como separador,
usar " - "; el "·" de multiplicación en fórmulas sí), motor `taludes/motor/` intocable, **ningún valor ni fórmula
nuevos sin respaldo**: las fórmulas salen de `docs/bases_de_calculo.md` (secciones 3 a 6) y las citas normativas, de lo
que ya devuelven las normas (`Cita`, `Paso`); las referencias bibliográficas solo las que aparezcan en
`bases_de_calculo.md`. Nunca `QT_QPA_PLATFORM=offscreen`.

**Modelo a seguir: la memoria de ZeroBeam**, que se copia y adapta:
`..\Beam_Design_py\beam_design\memoria.py` (`tx`, `num`, `tabla`, `figura`, `lista_mensajes`, `preambulo`, `portada`,
`buscar_tectonic`, `entorno_tectonic`, `opciones_tectonic`, `generar`) y `gui\memoria_pestana.py`. Mismo preámbulo,
mismos colores y comandos (`\cumple`, `\nocumple`, `\ok`, `\mal`, `\aviso`, entorno `calculo`), misma portada con
logo, pie con derechos y "Página x de y". Tectonic está en el PATH (`C:\Users\andre\tools\tectonic\tectonic.exe`):
`buscar_tectonic` lo busca como en ZeroBeam, sin escribir rutas de usuario en el código.

## Contenido de la memoria (aprobado en el diseño, sección 10)

Portada - Índice - 1 Información general - 2 Datos de diseño - 3 Sismo y criterios de la norma - 4 Análisis - 5 Resultados
- 6 Resumen y conclusiones - Anexos (notación y referencias).

1. **Información general:** objeto y alcance; norma aplicada y condición (permanente o temporal); unidades (Sistema MKS);
   metodología (equilibrio límite, Fellenius y Bishop simplificado, búsqueda del círculo crítico por grilla de
   centros y niveles de tangencia) con las fórmulas de `bases_de_calculo.md` en modo "completo"; **criterios del
   programa que la memoria debe decir expresamente:**
   - las cargas externas se toman de **servicio** (factor 1.0 salvo que el usuario ponga otro) y no reciben fuerza
     sísmica;
   - la variante de Fellenius usada (clásica `u·Δl` o la de Hvorslev `u·Δl·cos²α`) y que Bishop usa la `b = Δl·cos α`;
   - si el nivel freático quedó por encima del terreno, se recorta a la superficie (aviso `agua_sobre_terreno`);
   - el ángulo de la base de cada dovela es el de la cuerda del arco;
   - si la norma es **CE.020**: el kh lo definió el profesional (la norma no da fórmula) y es su criterio;
   - kv, si es distinto de 0.
2. **Datos de diseño:** figura del modelo (estratos, nivel freático, cargas), tabla de coordenadas de la superficie,
   de cada contacto y del nivel freático, `y_fondo`, γ_w, cargas (tablas), materiales (γ_nat, γ_sat, c', φ') y qué
   material tiene cada estrato.
3. **Sismo y criterios de la norma:** norma y condición, datos ingresados, el **procedimiento de kh paso a paso**
   (descripción, fórmula, valor, referencia, de `CoeficienteSismico.pasos`), kv y los FS mínimos con sus citas.
4. **Análisis:** modo (búsqueda o círculo definido), grilla, tangencias, opciones (n dovelas, variante, profundidad y
   peso mínimos, refinamiento), cuántos círculos se evaluaron/validos/descartados y por qué (de `ResultadoBusqueda`).
5. **Resultados:** por cada condición (estática y pseudo-estática) y cada método: círculo crítico (centro, radio,
   entrada y salida), FS, mínimo, margen y estado con `\cumple`/`\nocumple`/"inestable"/"sin resultado" (usar
   `formato.fs_texto`); figura del círculo con dovelas; mapa de FS (solo búsqueda); tabla de dovelas del crítico de
   Bishop (completa en nivel "completo"; en "resumido", solo los totales); avisos del motor y de la capa.
6. **Resumen y conclusiones:** tabla resumen condición x método, estado global CUMPLE / NO CUMPLE (si no cumple,
   banner rojo en la portada como en ZeroBeam), observaciones, firmas.
Anexos: notación y referencias (solo las de `bases_de_calculo.md` y las citas de la norma usada).

Niveles: `completo` (fórmulas, sustituciones y tabla de dovelas completa) y `resumido` (solo tablas y totales).

## Arquitectura

| Archivo | Qt | Contenido |
|---|---|---|
| `taludes/rutas.py` | no | `empaquetado()`, `datos_usuario()` -> `%LOCALAPPDATA%\ZeroSlope` (adaptado de ZeroBeam) |
| `taludes/memoria.py` | no | construcción del `.tex` y compilación; recibe `Proyecto`, `ResultadoCalculo`, rutas de figuras y opciones |
| `taludes/gui/figuras.py` | sí | genera los PNG de la memoria con los lienzos de la interfaz |
| `taludes/gui/pestana_memoria.py` | sí | pestaña Memoria |

`memoria.documento(proyecto, resultado, figs, opciones) -> str` (puro, probable sin Tectonic) y
`memoria.generar(proyecto, resultado, ruta_pdf, figs=None, opciones=None, compilar=True) -> ResultadoMemoria`
(escribe `<nombre>_archivos/` junto al PDF con el `.tex`, figuras y logo, y compila; `RuntimeError` con el final del
registro si falla; `FileNotFoundError` en español si no hay Tectonic). `OpcionesMemoria`: `nivel` ("completo" |
"resumido"), `incluir_mapa: bool`, `incluir_dovelas: bool`. La memoria **no recalcula nada**: solo usa el
`ResultadoCalculo` (y `Proyecto` para los datos).

Datos extra del documento (van en `proyecto.datos`, que ya es un dict de textos; añadir las claves con valor "" por
omisión sin romper archivos antiguos): `codigo`, `titulo_calculista`, `registro`, `revisor`, `numero_memoria`,
`revision`, `plano`. El diálogo de Proyecto ya tiene proyecto, ubicación, cliente, calculista, fecha y notas: los
extras se editan en la pestaña Memoria, por `documento.editar` (fusionando ediciones de texto consecutivas).

## Tareas (un commit por tarea)

**T1. `rutas.py` y datos del documento** (`tests/test_memoria_datos.py`): `datos_usuario()` crea la carpeta bajo
`LOCALAPPDATA` (la prueba la redirige con `monkeypatch`); las claves extra existen en un proyecto nuevo y en uno
abierto de un `.talud` anterior; ida y vuelta JSON; `poner_dato(clave, valor)` (si ya existe una operación igual del
diálogo, reutilizarla) rechaza claves desconocidas.

**T2. Núcleo de `memoria.py`** (`tests/test_memoria_latex.py`): copiar y adaptar `tx` (caracteres especiales y
símbolos griegos/matemáticos; añadir `γ`, `φ`, `α`, `Δ`, `Σ`, `·`, `≥`, `≤`, `°`, `²`, `³`, `₁`... lo que haga falta
y que `tx("γ_nat")` produzca subíndice correcto: convertir `x_abc` simple en `x$_{\mathrm{abc}}$` solo donde el texto
lo pida con una función aparte `sub()`, no en `tx`), `num`, `tabla`, `figura`, `preambulo`, `portada`,
`buscar_tectonic`/`entorno_tectonic`/`opciones_tectonic`. Pruebas: `tx` escapa `& % $ # _ { } ~ ^ \`; `num(1.23456, 3)
== "1.235"` con punto decimal; la portada contiene el nombre del proyecto y no contiene " · "; con
`resultado.estatico` no cumple aparece el banner de NO CUMPLE (usar un resultado real de `calculo.ejecutar` sobre un
proyecto conocido o uno construido a mano con las dataclasses).

**T3. Secciones 1 a 4** (`sec_general`, `sec_datos`, `sec_sismo`, `sec_analisis`; `tests/test_memoria_secciones.py`).
Pruebas sobre el texto: para el ejemplo con NEC aparecen la cita de la tabla de kh y el valor `kh` con 3 decimales;
con CE.020 aparece la frase del kh como criterio del profesional; con Personalizada aparece que kh y FS mínimos los
definió el usuario; las tres frases de criterio (cargas de servicio, variante de Fellenius, recorte del agua) están
siempre; con cargas se listan sus tablas, sin cargas no hay tabla vacía; ningún " · "; todos los símbolos pasan por
`tx`.

**T4. Secciones 5 y 6, anexos, `documento()` y `generar()`** (`tests/test_memoria_documento.py`, y
`tests/test_memoria_pdf.py` que compila de verdad con Tectonic y se salta con `pytest.skip` si no está): resultados
por condición/método, tabla de dovelas (n filas + totales; resumido: solo totales), resumen, anexos; `documento()`
arma todo y respeta `OpcionesMemoria`; `generar(..., compilar=False)` escribe `.tex`, logo y figuras en
`<nombre>_archivos/`; `generar` con compilación produce un PDF > 0 bytes cuyo texto (extraído con pymupdf) contiene
"MEMORIA DE CÁLCULO", el nombre del proyecto y los FS mostrados; un `.tex` con un error de LaTeX provoca `RuntimeError`
(probar inyectando un comando inválido en `datos`... o con una función interna que compile un texto roto).

**T5. Figuras** (`gui/figuras.py`; prueba de humo en `tests/test_gui_figuras.py`): `generar_figuras(proyecto,
resultado, carpeta, opciones) -> dict[str, str]` crea con los lienzos existentes (`LienzoModelo`/`LienzoResultados`
u homólogos, fuera de pantalla con `WA_DontShowOnScreen`, tamaño fijo 1100 x 600, **sin marca de agua del lienzo**:
la memoria ya tiene el logo) y exporta con `Lienzo.exportar_png`: `modelo.png`, `critico_<condicion>_<metodo>.png`
(4 en total; si el crítico de Fellenius y el de Bishop coinciden se pueden generar los 4 igual) y, en modo búsqueda,
`mapa_<condicion>_<metodo>.png`. Prueba: se crean los PNG esperados con tamaño > 0 y dimensiones 1100 x 600 escaladas
por la `escala` de `exportar_png`; modo círculo no crea mapas.

**T6. Pestaña Memoria e integración** (`gui/pestana_memoria.py`, `gui/app.py`). Va después de Resultados. Izquierda
(`estilo.columna_izquierda`): grupos "Documento" (campos extra: código, número de memoria, revisión, plano, título del
calculista, registro, revisor), "Contenido" (nivel completo/resumido, casillas incluir mapa y tabla de dovelas) y
botón primario **Generar memoria**; derecha: el índice de la memoria como lista informativa (estilo de ZeroBeam
`INDICE`) y una línea de estado. **Generar** exige un resultado vigente: sin él, mensaje claro ("Calcule primero en
la pestaña Análisis") y el botón deshabilitado; pide la ruta con `mensajes.guardar` (nombre sugerido
`Memoria_<proyecto>.pdf`), genera figuras en la carpeta de trabajo, compila **en un hilo** (patrón de `gui/trabajo.py`:
el hilo no toca widgets, se bloquea la edición mientras compila como con el cálculo) y al terminar abre el PDF con
`os.startfile` tras preguntar con "Sí"/"No". Errores (Tectonic ausente, compilación fallida) en un cuadro de
mensaje en español, sin trazas. Las pruebas de humo sustituyen los diálogos y `os.startfile`: sin resultado el botón
está deshabilitado; con resultado y Tectonic disponible se genera el PDF en `tmp_path` (saltar si no hay Tectonic);
cambiar un extra del documento actualiza `proyecto.datos`.

**T7. Ejemplo, capturas y cierre.** `docs/fuentes/memoria_ejemplo.py` genera `docs/Memoria_ejemplo.pdf` (y su carpeta
`_archivos`) con el proyecto de ejemplo calculado y NEC (zona y suelo cualquiera válidos), nivel completo. Renderizar
con pymupdf las páginas a PNG en una carpeta temporal y **mirar con Read** portada, índice, una página de datos, una
de sismo, una de resultados con figura y la del resumen: sin texto cortado, sin figuras fuera de página, sin " · ",
sin cuadros vacíos. Captura de la pestaña Memoria en `docs/validacion/fase7_pestana_memoria.png` (con
`docs/fuentes/captura_fase7.py`). Actualizar `CLAUDE.md`: tabla de fases (fase 7 "Lista para revisión del autor,
rama `fase7-memoria`", fase 8 "siguiente"), mapa de archivos nuevos, comando del ejemplo, número de pruebas, y quitar
de "Pendientes conocidos" lo de la memoria que quedó resuelto. Suite completa en verde (`python -m pytest -q`).

## Fuera de alcance
Caché de Tectonic para uso sin internet y empaquetado (fase 9, instalador); PDFs de validación (fase 8); memoria
en otros idiomas; exportar a Word. Si el plan choca con la realidad del código, resolver con el criterio más simple y
anotarlo como "ruling" (qué y por qué) en el reporte final.

## Review Focus
Memoria sin recalcular (solo `ResultadoCalculo`); criterios del programa siempre explícitos (servicio, variante,
agua, kh de la CE.020); formato de números coherente con la interfaz (FS 3 decimales, kh 3, "> 100 (sin mecanismo de
falla)"); caracteres especiales y símbolos bien escapados; PDF sin desbordes ni páginas con figuras cortadas;
ningún " · " ni azul marino; el motor intacto (`git diff main -- taludes/motor` vacío).
