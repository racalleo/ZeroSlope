# Fase 9 - Pulido para la venta, tanda 1: tema, dibujo, resultados, unidades y manual

Rama `fase9-pulido` (sale de `main`; ya tiene el commit del ícono y los logos nuevos). Un solo subagente Sonnet la
ejecuta con TDD donde aplique y un commit por tarea (en español, con la línea `Co-Authored-By`). Todo en español.
Después de esta tanda vienen (otras fases, **no** en esta): memoria adaptable por usuario (perfil de empresa) y
los métodos Janbu simplificado y Morgenstern-Price. No adelantarlas.

Reglas fijas: marca COTA CERO en la **interfaz** (verde #08FE75 con negro, #05B957 en bordes finos); nunca " · " como
separador (usar " - "; el "·" de multiplicación en fórmulas sí); el motor `taludes/motor/` **no se toca** (todo lo de
unidades y tramas es de presentación); nunca `QT_QPA_PLATFORM=offscreen`; capturas con `WA_DontShowOnScreen` + `grab()`.
Los cálculos internos siguen en MKS (tonf, m); el proyecto guarda siempre valores internos.

Ya hecho (no rehacer): ícono y logos en `taludes/gui/recursos/`: `zeroslope.png/.ico/.svg` (ícono a color, sin fondo),
`zeroslope_mono_negro.png/.svg` y `zeroslope_mono_blanco.png/.svg` (monocromáticos, sin fondo). Generador:
`docs/fuentes/logo_zeroslope.py`.

## Tareas (un commit por tarea, en este orden)

**T1. Tema claro y oscuro seleccionable.**
- `taludes/gui/tema.py` (sin lógica de Qt en los datos): `Tema` con los colores como atributos (fondo de ventana,
  tarjeta, texto, texto atenuado, borde, selección, campo, encabezado de tabla, fondo de lienzo, cuadrícula, ejes, texto
  del dibujo, borde de estratos, etc.) y dos instancias `CLARO` y `OSCURO`. El verde de la marca (#08FE75 y #05B957) es
  el acento en los dos. El tema oscuro: fondos #1e1e1e / #262626 / #2d2d2d, texto #e6e6e6, bordes #3c3c3c; que todo se
  lea con contraste suficiente (revisar con capturas).
- `estilo.py`: `QSS` y `paleta_clara()` pasan a generarse desde un `Tema` (`hoja_estilo(tema)`, `paleta(tema)`); los
  íconos del check y de la flecha deben verse en oscuro (versión clara de los SVG).
- Selección en un menú nuevo **Ver > Tema** con "Claro" y "Oscuro" (casillas excluyentes). Se guarda en
  `%LOCALAPPDATA%\ZeroSlope\config.json` (módulo `taludes/configuracion.py`, sin Qt: `cargar()`, `guardar()`, claves
  `tema` e `unidades`; tolera archivo ausente o dañado) y se aplica al abrir; el cambio se aplica **en vivo** a toda la
  ventana, diálogos y lienzos. Predeterminado: Claro.
- Todos los lienzos (`lienzo_talud`, `lienzo_analisis`, `lienzo_resultados`, mapa de FS) leen sus colores del tema
  activo y se redibujan al cambiarlo. **Las figuras de la memoria y "Guardar imagen" se dibujan siempre con el tema
  claro** (papel), sea cual sea el tema de la pantalla.
- Pruebas: `configuracion` (ida y vuelta, archivo dañado), `tema` (los dos temas definen los mismos atributos; contraste
  texto/fondo >= 4.5:1 calculado en la prueba), de humo: cambiar el tema actualiza la hoja de estilo, los lienzos y el
  archivo de configuración; las figuras de memoria salen claras con la ventana en oscuro.

**T2. Fuera la marca de agua del lienzo.** Quitar la marca de agua de todos los lienzos de la interfaz (y su recurso
`marca_agua.png` si queda sin uso, junto con su código en `qtk.py`). Mantener el ícono y los derechos reservados en el
pie. Prueba: ningún lienzo pinta marca de agua (el método ya no existe).

**T3. Materiales con tramas.**
- `MaterialDatos` gana el campo `trama: str` (valores: "ninguna", "arena", "arcilla", "limo", "grava", "relleno",
  "roca", "turba"; por omisión "ninguna"); persiste en el `.talud` (archivos antiguos: "ninguna"); `proyecto_ejemplo`
  asigna "relleno" a Relleno y "arcilla" a Arcilla; `poner_material`/`modificar_material` validan el valor.
- `taludes/gui/tramas.py`: dibuja cada trama sobre el polígono del estrato **en tinta oscura sutil** (se adapta al
  tema: tinta negra al 35 % en claro, blanca al 30 % en oscuro) con motivos geométricos hechos con `QPainter` y el
  polígono como recorte (clip), **sin imágenes**: arena = puntos pequeños en cuadrícula escalonada; arcilla = líneas
  horizontales cortas discontinuas; limo = puntos y trazos alternados; grava = círculos y óvalos pequeños; relleno =
  diagonales a 45°; roca = bloques/ladrillos en "L" y rectángulos; turba = trazos curvos cortos. El tamaño del motivo
  es **constante en pantalla** (no escala con el zoom). Todas las demás partes del dibujo (cargas, nivel freático)
  siguen encima.
- Pestaña Materiales: columna "Trama" con combo y una muestra (cuadrito de 28 x 18 con la trama y el color) en cada
  fila. **Leyenda** en el dibujo (esquina inferior izquierda, sobre una tarjeta semitransparente): una muestra y el
  nombre de cada material **usado** por algún estrato, en Geometría, Materiales, Análisis y Resultados y en las
  figuras de la memoria.
- Pruebas: persistencia, validación, `tramas.dibujar` sobre un `QImage` (cada trama pinta algo dentro del polígono y
  nada fuera), leyenda con solo los materiales usados.

**T4. Círculo crítico sin el círculo completo + etiquetas sin superponer.**
- En `lienzo_resultados` (y en las figuras de memoria que lo usan): dibujar **solo el arco de falla** (de entrada a
  salida), no el círculo completo. El centro se muestra como un punto pequeño con su coordenada **solo si cabe en la
  vista**; la vista se encuadra a **talud + arco de falla (con un margen)**, nunca para incluir el centro. Se quita la
  línea del radio al centro cuando el centro queda fuera. Las dovelas se mantienen (negras, discontinuas).
- Etiquetas: las de estrato ("Estrato 1 - Relleno"), las de carga y los recuadros de información se colocan con un
  algoritmo sencillo de **evitar colisiones**: lista de candidatos de posición (centro del estrato visible, y
  desplazamientos), se elige el primero cuyo rectángulo no corte otra etiqueta ni el recuadro de información; cada
  etiqueta lleva un fondo semitransparente del color de la tarjeta (alfa 0.75) y nunca se dibuja sobre la leyenda. Si
  la etiqueta de un estrato no cabe, se omite (la leyenda ya identifica el material). Lógica pura en
  `taludes/gui/etiquetas.py` (sin Qt: recibe rectángulos y devuelve posiciones).
- Pruebas: `etiquetas` (casos sin colisión, con colisión que se resuelve, sin posición posible = se omite), el
  encuadre ignora el centro lejano (comparando los límites de la vista con y sin centro), el arco dibujado va de
  `x_entrada` a `x_salida`.

**T5. Pestaña Resultados rediseñada.** Hoy deja media pantalla vacía y los avisos son alarmistas y repetidos.
- Subpestaña **Resumen**: a la izquierda, **dos tarjetas de veredicto** (Estática y Pseudo-estática), cada una con el
  estado global de la condición en grande (CUMPLE / NO CUMPLE / INESTABLE, con el color de estado), el FS de Bishop y
  el de Fellenius con su mínimo y su margen, y kh; debajo, la tabla detallada actual (con encabezados con subíndices).
  A la derecha, el dibujo del círculo crítico de la condición y método elegidos ocupando el espacio (reutiliza el
  lienzo de "Círculo crítico", en el tema activo). Un recuadro de veredicto general arriba ("Veredicto: CUMPLE" o "NO
  CUMPLE: n observaciones") con el mismo criterio que la memoria (`memoria.veredicto`).
- **Avisos** con jerarquía: se **deduplican** (mismo texto en estática y pseudo-estática = una línea, con "(estática y
  pseudo-estática)"), los informativos (agua sobre el terreno) en gris con un ícono "i", y los que requieren acción
  (crítico en el borde de la grilla) en ámbar, no rojo, con un botón **"Ampliar grilla y calcular de nuevo"** que
  amplía la grilla de centros y el rango de tangencias un 30 % hacia el lado del borde alcanzado (usa
  `proyecto.poner_analisis`) y dispara el cálculo (reutilizar el flujo de la pestaña Análisis; sin duplicar código).
  El rojo queda solo para "no cumple" e "inestable".
- Quitar la repetición de la sugerencia del borde (el motor ya la incluye; mostrar una sola frase).
- Tabla de dovelas: los **totales** pasan a una fila fija bajo la tabla (siempre visible), no la última fila.
- Pruebas: deduplicación de avisos (lógica sin Qt en un módulo propio `taludes/avisos.py` o en `formato.py`), botón
  de ampliar (la grilla crece 30 % del lado correcto y el proyecto cambia), tarjetas con el estado correcto en los
  cuatro casos (cumple / no cumple / inestable / sin resultado), totales fijos.

**T6. Sistema de unidades elegible, botón inferior derecho (como CSi).**
- `taludes/unidades.py` (sin Qt): sistemas **"tonf, m"** (el interno), **"kN, m"** y **"kgf, m"**. Para cada
  magnitud, factor de conversión desde el interno y etiqueta: fuerza por metro (tonf/m, kN/m, kgf/m), presión y
  cohesión (tonf/m², kPa, kgf/m²), peso unitario (tonf/m³, kN/m³, kgf/m³), momento por metro (tonf·m/m...). La
  longitud (m) y los ángulos no cambian. 1 tonf = 9.80665 kN = 1000 kgf. `convertir(valor, magnitud, sistema, "a_interna"|"de_interna")`,
  `etiqueta(magnitud, sistema)`, `decimales(magnitud, sistema)` (para mostrar sin ruido). El proyecto gana
  `unidades: str` ("tonf" | "kN" | "kgf", por omisión "tonf") que se guarda en el `.talud`; `Documento` la edita con
  `documento.editar` (deshacer/rehacer); la configuración global guarda la última elegida para los proyectos nuevos.
- **Botón en el extremo derecho de la barra de estado** que muestra el sistema actual ("tonf, m", "kN, m", "kgf, m") y
  al pulsarlo abre un menú con los tres; al elegir, **toda la interfaz se actualiza** (etiquetas y valores de las
  tablas, campos, la leyenda, textos de resultados): cargas, γ, c', γ_w, W, u, términos de dovelas, momentos,
  `P`, `q`. Los **campos de edición** muestran el valor convertido y al editar lo convierten de vuelta al interno.
  El motor y el `Proyecto` en memoria siguen en interno: se convierte solo en la capa de presentación
  (`gui/*`, `formato.py`, `memoria.py`).
- **Memoria:** las tablas y textos de la memoria usan el sistema del proyecto (etiquetas y valores convertidos),
  incluidos γ_w, cargas, materiales, dovelas y momentos. El kh, el FS y los ángulos no cambian.
- Pruebas: `unidades` (factores exactos, ida y vuelta con tolerancia 1e-9, etiquetas, que "tonf" sea la identidad),
  cambiar de sistema y volver deja el proyecto idéntico (sin deriva por redondeo), los campos convierten al
  editar (editar `P = 98.0665` en kN guarda `10.0` interno), el FS y el crítico no cambian al cambiar de sistema
  (ejecutar `calculo.ejecutar` con el mismo proyecto), la memoria con "kN" contiene "kN/m" y no "tonf/m" en las
  tablas de cargas y materiales, el botón de la barra de estado refleja el sistema y lo cambia.

**T7. PDF sobrios (gris, negro y blanco) y logos monocromáticos.** Aplica a **todos** los PDF del programa: memoria de
cálculo, validación, revisión normativa y el manual (T8).
- `taludes/memoria.py` y `docs/fuentes/latex_doc.py`: el preámbulo cambia la paleta: sin verde. Acento = negro/gris
  oscuro (#222222), grises para filas alternas y fondos (#F2F2F2, #E6E6E6), líneas finas en gris (#999999). Los títulos
  de sección con un recuadro en gris oscuro con número blanco, no verde. Encabezado con el logo monocromático negro
  (`zeroslope_mono_negro.png`, ya no el de COTA CERO) y filete gris. Mantener los comandos de estado con **forma y
  peso**, que se distinguen también en blanco y negro: `\cumple` = recuadro gris oscuro con texto blanco y "✓";
  `\nocumple` e `inestable` = recuadro con borde negro grueso, fondo blanco, texto negro en negrita y "✗"; un único rojo
  apagado (#8B2E2E) **solo** para el texto "NO CUMPLE" y el banner de la portada. Nada de verde.
- La portada de la memoria usa el logo monocromático grande y "MEMORIA DE CÁLCULO"; el pie queda como está
  (derechos de COTA CERO) hasta la siguiente fase, donde el perfil de empresa lo reemplaza: dejar un comentario
  `# TODO(perfil de empresa)` en el pie y en el logo del encabezado, y **no** añadir nada nuevo de COTA CERO al
  contenido del usuario.
- Los PDF propios (validación, revisión normativa, manual) mantienen "COTA CERO INGENIERÍA" como autora en la portada
  y el pie, con la misma paleta sobria.
- Regenerar todos con `docs/fuentes/generar_ayuda.py` y `memoria_ejemplo.py` y **mirar páginas con Read** (portada,
  una de tablas, una con figura, una con estados CUMPLE/NO CUMPLE): sin verde, legibles, sin texto cortado.
- Pruebas: el `.tex` de la memoria no contiene "08FE75", "05B957" ni el nombre del archivo `logo_cota_cero`;
  contiene el logo monocromático; los comandos de estado siguen existiendo; los PDF compilan.

**T8. Manual de inicio rápido.** `docs/fuentes/manual.py` genera `taludes/ayuda/Manual_inicio_rapido_ZeroSlope.pdf`
(unas 10-14 páginas, sobrio, con capturas reales de la interfaz hechas con `WA_DontShowOnScreen`, tema claro):
1. Qué hace el programa y qué no (superficies circulares, Fellenius y Bishop simplificado, sin grieta de tracción ni
   refuerzos; las normas disponibles).
2. Primer proyecto en 7 pasos con el ejemplo: datos del proyecto, geometría (dibujar y editar por tabla, ajuste a
   la grilla, deshacer), materiales con tramas, sismo y norma, análisis (búsqueda, grilla, tangencias, dovelas,
   variante de Fellenius), resultados (veredicto, círculo crítico, mapa de FS, dovelas), memoria.
3. Atajos y trucos (tabla: Ctrl+N/O/S/Z/Y/D, rueda, botón central, Supr, Enter, Esc, ajuste a grilla), cambio de
   unidades y de tema, guardar imagen.
4. Cómo leer los resultados (FS, mínimo, margen, estados cumple / no cumple / inestable, kh, qué significa que el
   crítico quede en el borde de la grilla).
5. Solución de problemas (el crítico en el borde, "sin resultado", agua sobre el terreno, falta Tectonic para la
   memoria) y dónde se guardan configuración y errores (`%LOCALAPPDATA%\ZeroSlope`).
- Todo el texto sale de lo que el programa hace (no inventar funciones); las capturas se regeneran con el script.
- Menú **Ayuda**: añadir "Manual de inicio rápido" (primero de la lista); `ayuda.DOCUMENTOS` y sus pruebas se
  actualizan; la autoprueba comprueba que el manual existe en `taludes/ayuda/`.

**T9. Cierre.** Capturas nuevas de las 5 pestañas en claro y 2 en oscuro en `docs/validacion/fase9_*.png` (script
`docs/fuentes/captura_fase9.py`) y **mirarlas con Read**: sin textos cortados, tramas visibles pero sutiles, leyenda
bien colocada, etiquetas sin superponer, tema oscuro legible, botón de unidades visible. Actualizar `CLAUDE.md`
(tabla de fases: fase 9 pasa a "Pulido para la venta, tanda 1", lista para revisión, rama `fase9-pulido`; las fases 10
Instalador y 11 Licencias se renumeran; añadir las fases nuevas pendientes "Memoria adaptable" y "Janbu y
Morgenstern-Price"; mapa de archivos nuevos; comandos; número de pruebas). Suite completa en verde.

## Fuera de alcance
Perfil de empresa y logo del usuario en la memoria; Janbu y Morgenstern-Price; instalador; licencias; otros idiomas;
exportar a DXF o Excel; asistente de talud y biblioteca de materiales. Si el plan choca con la realidad del código,
resolver con el criterio más simple y anotarlo como "ruling" (qué y por qué) en el reporte final.

## Review Focus
El motor intacto (`git diff main -- taludes/motor` vacío); unidades convertidas solo en la presentación (el cálculo y el
archivo siempre en interno, sin deriva); figuras de memoria y "Guardar imagen" siempre en tema claro; ningún " · " ni
verde en los PDF; tema oscuro legible en diálogos y tablas; cambios en vivo sin bucles de refresco; la memoria sigue
sin recalcular.
