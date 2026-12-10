# Fase 8 - PDFs de validación, menú Ayuda y autoprueba

Rama `fase8-validacion` (sale de `main`). Un solo subagente Sonnet la ejecuta con TDD donde aplique y un commit por
tarea (en español, con la línea `Co-Authored-By`). Todo en español.

Reglas fijas: MKS (los casos ACADS están en kN y no se convierten: el FS es adimensional), marca COTA CERO (verde
#08FE75 con negro, #05B957 en bordes finos, nunca " · " como separador, usar " - "; el "·" de multiplicación en
fórmulas sí), motor `taludes/motor/` intocable, **ningún valor normativo ni de referencia nuevo sin respaldo**: todo
sale de los scripts ya existentes, de las normas en código (`Cita`, `Paso`) y de `docs/bases_de_calculo.md`. Si una
cifra no se puede respaldar, no entra al PDF. Nunca `QT_QPA_PLATFORM=offscreen`.

**Modelo a seguir (ZeroBeam):** `..\Beam_Design_py\docs\fuentes\latex_doc.py` (documento LaTeX con la identidad de la
marca), `generar_ayuda.py`, `validacion_unificada.py`, `beam_design/autoprueba.py` y `main.py` (registro de errores y
`--autoprueba`). Mismo preámbulo y colores que `taludes/memoria.py` (`preambulo`, `tx`, `tabla`, Tectonic).

## Qué se entrega

1. **`taludes/ayuda/Validacion_ZeroSlope.pdf`**: validación numérica (lo que se muestra a quien compra).
2. **`taludes/ayuda/Revision_normativa_ZeroSlope.pdf`**: valores y citas de cada norma tal como los usa el programa.
3. **`taludes/ayuda/Memoria_ejemplo.pdf`**: copia de `docs/Memoria_ejemplo.pdf` (se regenera con el script existente).
4. **Menú Ayuda** del programa que abre esos PDF.
5. **`python main.py --autoprueba <carpeta>`**: prueba sin ventanas del programa completo, con reporte y código de salida.

## Validación numérica (PDF 1)

Contenido, en este orden:
1. **Introducción:** qué se valida, definición de diferencia `(programa - referencia) / referencia · 100`, criterios
   (≤ 0.5 % con las mismas dovelas; ≤ 3 % frente a otros programas, explicando cada diferencia) y alcance (superficies
   circulares, sin grieta de tracción ni refuerzo).
2. **Motor con dovelas dadas** (Maple y PUCE A, B, C, estático y pseudo-estático): contenido de
   `docs/validacion/fase1.md` (tabla, diferencia máxima, notas, referencia GEO5).
3. **Geometría y discretización** (ACADS 1a, 1c, 1d y Yamagami-Ueta frente a Slide2, barrido grueso): `fase2.md` con
   las figuras `fase2_*.png`.
4. **Búsqueda del círculo crítico:** `fase3.md` con las figuras `fase3_*.png` y la prueba de rendimiento.
5. **Ruta completa del programa (nuevo):** los mismos cuatro casos pero ejecutados por el camino real del usuario,
   `Proyecto` -> `calculo.ejecutar` (el mismo de la ventana y de la memoria), con norma Personalizada (kh y FS mínimos
   puestos a mano: kh = 0 para 1a, 1c y Yamagami; kh = 0.15 para 1d), búsqueda por la grilla propuesta. Tabla frente a
   Slide2 con Bishop y, para Yamagami-Ueta, el ordinario. Criterio ≤ 3 %. Datos en `docs/validacion/fase8_ruta_completa.md`
   generado por `docs/fuentes/validacion_fase8.py`. Los modelos están en `tests/casos_geometria.py`; para convertir un
   `Modelo` en `Proyecto` ya existe el helper `proyecto_desde_modelo` de las pruebas de la fase 6: moverlo a un módulo
   reutilizable (`taludes/proyecto.py` como `Proyecto.desde_modelo(modelo)` si no existe) sin cambiar su
   comportamiento.
6. **Pruebas automáticas:** nº de pruebas de la suite y resultado (el script ejecuta `python -m pytest -q` y lee el
   resumen; si falla, el PDF no se genera) agrupadas por área (motor, geometría, búsqueda, normas, interfaz, memoria)
   por el nombre de archivo.
7. **Conclusiones:** tabla resumen con la diferencia máxima de cada bloque y limitaciones conocidas (lo de
   "Pendientes conocidos" de `CLAUDE.md` que afecte al cálculo).

## Revisión normativa (PDF 2)

Generado **desde el código** (`NORMAS[...]`), así no puede discrepar del programa. Por norma (NEC, NSR-10, CE.020,
Personalizada): país y documentos, campos que pide (con unidades y rangos), cómo se calcula kh (fórmula), tablas
que usa (listas completas de opciones con sus valores, p. ej. Z y Fa de la NEC) con la `Cita` de cada valor, FS
mínimos (permanente y temporal) con cita, y un ejemplo numérico (kh paso a paso con `Paso` y `Cita`). Una sección
"Decisiones de interpretación" con lo de `CLAUDE.md` (NEC temporal 1.30 de la Tabla 5 frente a 1.25 de la Tabla 4;
NSR-10 a_max = Aa·Fa·I y relación K_ST de la Tabla H.5.2-1; CE.020 sin fórmula de kh) y los pendientes (ayuda de kh
desde la Z de la E.030). Fecha de verificación de cada norma: la que figure en `docs/bases_de_calculo.md`.

## Tareas (un commit por tarea)

**T1. Documento LaTeX de la validación** (`docs/fuentes/latex_doc.py`): clase/funciones para armar un PDF con la
identidad de la marca a partir de `taludes.memoria` (preámbulo, portada sencilla con título/subtítulo/fecha, pie con
derechos). Incluye un **convertidor de Markdown a LaTeX** mínimo y robusto para los `.md` de `docs/validacion/`:
encabezados `#`/`##`/`###`, párrafos, listas con guion, tablas de barras (`|`) con alineación y anchos razonables
(`longtable`/`tabularx`, texto pequeño si hay muchas columnas), `**negrita**`, `` `código` ``, imágenes `![](...)` si
las hay, y escape correcto de `% & _ # $` y símbolos (`·`, `≤`, `≥`, `Δ`, `φ`, `γ`, `α`, `κ`...; usa `memoria.tx`). Sin
" · " en el texto (el `·` de los `.md` que sea separador se sustituye por " - "; el de multiplicación se conserva:
**distinguir**: solo se sustituye " · " con espacios a ambos lados cuando no está dentro de una fórmula o expresión
numérica; si es ambiguo, cambiar el `.md` generador). Pruebas en `tests/test_docs_latex.py`: tablas, escapes,
encabezados y que el resultado no contiene " · ".

**T2. Ruta completa** (`docs/fuentes/validacion_fase8.py` + `tests/test_ruta_completa.py`): ver sección 5 de arriba.
La prueba automática exige |diferencia| ≤ 3 % para los cuatro casos por la ruta de `calculo.ejecutar` (mismas
referencias que `tests/casos_geometria.py`) y que el crítico de Bishop del caso 1(c) y el del barrido de la fase 3
coincidan en FS dentro de 1 %. Genera `docs/validacion/fase8_ruta_completa.md`.

**T3. Revisión normativa y validación en PDF** (`docs/fuentes/generar_ayuda.py`): arma y compila los dos PDF en
`taludes/ayuda/` (con carpeta `_archivos` como la memoria, ignorada por git salvo el `.tex` si ZeroBeam así lo hace;
seguir la costumbre de la memoria de ejemplo ya en el repositorio), regenera `docs/Memoria_ejemplo.pdf` con
`docs/fuentes/memoria_ejemplo.py` y la copia a `taludes/ayuda/`. Antes de armar el PDF 1, vuelve a ejecutar los
scripts de validación 1, 2, 3 y 8 (la fase 2 tarda ~2 min) para que los `.md` estén al día. **Verifica con Read**,
renderizando con pymupdf a PNG en una carpeta temporal: portada, una página de cada bloque de tablas, una con figura
y las de la revisión normativa; sin texto cortado, sin tablas fuera de página, sin " · ", sin cuadros vacíos.

**T4. Menú Ayuda** (`taludes/ayuda.py` sin Qt + `gui/app.py`): `ayuda.carpeta()` devuelve `taludes/ayuda/` en desarrollo
(y, si `rutas.empaquetado()`, la carpeta `ayuda` junto al ejecutable: `sys._MEIPASS` o `Path(sys.executable).parent`;
documentar en un comentario que el empaquetado real es de la fase 9); `ayuda.documentos()` devuelve la lista
`(título, ruta)` de los tres PDF que existan. En el menú **Ayuda**, antes de "Acerca de": "Validación del programa",
"Revisión normativa" y "Memoria de ejemplo", que abren el PDF con `os.startfile`; si el archivo falta, un mensaje en
español (`qtk.mensajes`). Pruebas: sin Qt, `documentos()` lista los tres cuando existen y omite los ausentes
(carpeta de prueba con `monkeypatch`); de humo, el menú tiene las 3 acciones y una acción llama a un
`os.startfile` sustituido con la ruta correcta.

**T5. Autoprueba** (`taludes/autoprueba.py` + `main.py`): `python main.py --autoprueba <carpeta>` (sin carpeta usa
`%TEMP%\ZeroSlope_autoprueba`) ejecuta, sin mostrar ventanas (puede crear una `QApplication` y usar lienzos con
`WA_DontShowOnScreen`, como las figuras de la memoria), estos pasos, cada uno aislado en un `try` que registra OK o
FALLA con la última línea del error: 1) cálculo del ejemplo (FS finitos de Bishop y Fellenius en las dos
condiciones); 2) **comprobación frente a referencia**: ACADS 1(c) por `calculo.ejecutar` con Personalizada kh = 0,
Bishop dentro de 3 % de 1.405 (así quien instala verifica el cálculo en su máquina); 3) guardar el proyecto de ejemplo
en `.talud` y reabrirlo con igualdad de contenido; 4) figuras de la memoria (PNG); 5) memoria PDF (si no hay Tectonic,
FALLA con el mensaje claro). Escribe `<carpeta>/autoprueba.txt` (programa, versión, fecha, `empaquetado`, ruta de
Tectonic, una línea por paso con tiempo) y devuelve código de salida 0 si todo salió OK, 1 si no. `main.py` además
registra cualquier excepción de arranque en `%LOCALAPPDATA%\ZeroSlope\error.txt` (como el `main.py` de ZeroBeam, sin
consola). Pruebas: `ejecutar(tmp_path)` devuelve los pasos esperados todos OK (el de la memoria se salta si no hay
Tectonic) y `autoprueba.txt` existe y menciona cada paso; un paso que lanza se registra como FALLA sin detener el
resto (probar con una función de paso inyectada que lance).

**T6. Cierre.** Actualizar `CLAUDE.md`: tabla de fases (fase 8 "Lista para revisión del autor, rama
`fase8-validacion`", fase 9 "siguiente"), comandos (`python main.py --autoprueba <carpeta>`, `python
docs/fuentes/validacion_fase8.py`, `python docs/fuentes/generar_ayuda.py`), mapa de archivos nuevos y número de
pruebas. Suite completa en verde (`python -m pytest -q`).

## Fuera de alcance
Empaquetado de la carpeta `ayuda` y de la caché de Tectonic (fase 9); página pública de descargas; nuevas normas o
casos de validación fuera de los ya trabajados. Si el plan choca con la realidad del código, resolver con el criterio
más simple y anotarlo como "ruling" (qué y por qué) en el reporte final.

## Review Focus
Cifras de los PDF idénticas a las de los `.md` y a las del programa (nada transcrito a mano); la revisión normativa sale
del código, no de texto copiado; tolerancias y diferencias bien rotuladas; ningún " · " ni azul marino; autoprueba
útil de verdad (falla si el cálculo se desvía); el motor intacto (`git diff main -- taludes/motor` vacío).
