# Memoria adaptable por usuario (perfil de empresa, textos, adjuntos, papel Carta y A4)

Se construye **sobre la rama `fase9-pulido`** (sin unir todavía: el autor aprobará la fase 9 junto con esto). Un solo
subagente Sonnet la ejecuta con TDD y un commit por tarea (en español, con la línea `Co-Authored-By`). Todo en español.

Reglas fijas: la **interfaz** conserva la marca COTA CERO (verde #08FE75 con negro); la **memoria del usuario** no lleva
nada de COTA CERO ni verde: es del usuario (su logo, su nombre, su color de acento) y de ZeroSlope (una línea
discreta en el pie, desactivable). Nunca " · " como separador (el "·" de multiplicación en fórmulas sí). Motor
`taludes/motor/` intocable. Nunca `QT_QPA_PLATFORM=offscreen`. La memoria **no recalcula**: usa el `ResultadoCalculo`.
Sin exportación a Word (decidido). Unidades: la memoria sigue el sistema del proyecto (ya implementado).

Lo que ya existe y se mantiene: `taludes/memoria.py` (`documento`, `generar`, `OpcionesMemoria`, `tx`, `sub`,
`veredicto`), `gui/figuras.py`, `gui/pestana_memoria.py`, PDF sobrios (gris, negro y blanco, estados `\cumple`,
`\nocumple`, `\inestable`), logos monocromáticos `zeroslope_mono_negro/blanco` en `taludes/gui/recursos/`.

## Tres niveles de personalización

1. **Perfil de empresa** (global del equipo, `%LOCALAPPDATA%\ZeroSlope\perfil\`): vale para todos los proyectos.
2. **Datos del proyecto** (dentro del `.talud`): logo del cliente, textos, revisiones, adjuntos.
3. **Opciones de cada memoria:** secciones, nivel, papel.

## Datos

### `taludes/perfil.py` (sin Qt)
```
@dataclass
class PerfilEmpresa:
    nombre: str = ""; direccion: str = ""; telefono: str = ""; correo: str = ""; web: str = ""
    color_acento: str = "#222222"      # #RRGGBB
    pie: str = ""                      # texto con variables {empresa} {proyecto} {fecha} {anio}
    mostrar_zeroslope: bool = True     # línea "Calculado con ZeroSlope"
    papel: str = "A4"                  # "A4" | "Carta"
PALETA_ACENTO: tuple[tuple[str, str], ...]   # (nombre, hex): Negro #222222, Grafito #3A3F44, Gris piedra #5B5B5B,
                                             # Azul acero #3B5B7A, Verde bosque #2F5D50, Burdeos #6B2D3C, Ocre #8A6A2F
cargar(carpeta=None) -> PerfilEmpresa          # carpeta por omisión: rutas.datos_usuario()/"perfil"; tolera ausente o dañado
guardar(perfil, carpeta=None)                  # perfil.json UTF-8
ruta_logo(carpeta=None) -> Path | None         # perfil/logo.png si existe
importar_logo(origen, carpeta=None, convertir_svg=None) -> Path
quitar_logo(carpeta=None)
validar_color(texto) -> str                    # normaliza "#RRGGBB" en mayúsculas; ValueError en español si es inválido o si
                                               # el contraste del color con blanco es < 4.5:1 (el texto blanco sobre el acento
                                               # debe leerse)
pie_formateado(perfil, datos_proyecto, hoy=None) -> str    # sustituye las variables; una desconocida se deja tal cual
```
`importar_logo`: acepta `.png`, `.jpg`, `.jpeg` y `.svg` (el SVG se rasteriza con la función `convertir_svg(ruta,
ancho)` que inyecta la interfaz con `QtSvg`; sin ella, `ValueError`). Valida: archivo existe, <= 8 MB, abre como imagen
(Pillow), ancho y alto >= 100 px; normaliza **siempre a PNG** con canal alfa, reduce a un ancho máximo de 2000 px
conservando la proporción y lo guarda como `perfil/logo.png`. Errores en español, sin trazas. Pillow se declara en
`pyproject.toml`.

### Datos nuevos en `Proyecto` (persisten en el `.talud`; archivos antiguos reciben los valores por omisión)
```
memoria: dict = {
  "alcance": None,            # None = texto base del programa; str = texto del usuario
  "observaciones": "",        # texto libre del profesional (va a la sección de conclusiones)
  "revisiones": [],           # [{"rev","fecha","elaboro","descripcion"}]; vacío = una fila "0 / fecha / calculista / Emisión para revisión"
  "logo_cliente": None,       # {"formato": "png"|"jpeg", "datos": base64} | None
  "adjuntos": [],             # [{"titulo", "formato", "datos": base64}]
}
```
Operaciones atómicas (como las demás): `poner_memoria_texto(clave, valor)` (solo "alcance" y "observaciones"),
`poner_revisiones(lista)` (valida campos de texto, máximo 12 filas), `poner_logo_cliente(bytes | None)`,
`agregar_adjunto(bytes, titulo)`, `poner_titulo_adjunto(i, titulo)`, `mover_adjunto(i, paso)`, `borrar_adjunto(i)`.
Las imágenes se validan con Pillow, se **reducen a 1600 px** de ancho máximo y se guardan en PNG o JPEG
(JPEG calidad 85 si la original era JPEG) y el total de los adjuntos y el logo del cliente no puede pasar de 8 MB
(`ValueError` en español). Editar solo `datos`, `unidades` o `memoria` **no invalida** el resultado (extender la regla
de `Documento.editar`).
El proyecto de ejemplo: `calculista` "Nombre Apellido", `titulo_calculista` "Ing. Civil", `revisor` "Nombre Apellido"
(así desaparece el "Ing. Civil Ing. Responsable" de la portada).

## Cambios en `memoria.py` (puro, sin Qt)

`OpcionesMemoria` gana: `papel: str | None = None` (None = el del perfil), `incluir_listas: bool = True` (lista de
figuras y de tablas), `incluir_limitaciones: bool = True`, `incluir_adjuntos: bool = True`.
`documento(proyecto, resultado, figs, opciones, perfil=None, logos=None)` y
`generar(proyecto, resultado, ruta_pdf, figs=None, opciones=None, compilar=True, perfil=None)`: con `perfil=None` se
carga el del disco; el logo de la empresa y el del cliente y los adjuntos se **escriben en `<nombre>_archivos/`** y se
referencian ahí. Para las pruebas el perfil y sus archivos se inyectan (sin tocar el del usuario).

- **Preámbulo:** `a4paper` o `letterpaper` con los mismos márgenes; el acento (`\definecolor{acento}`) y sus
  derivados (acento al 10 % para filas y fondos: `acento!10!white`) salen del perfil; los grises, los estados y el
  rojo apagado de NO CUMPLE no cambian. Recuadros de sección, filetes y encabezados de tabla usan `acento`. Debe seguir
  compilando con la paleta de `PALETA_ACENTO` completa (probar cada color).
- **Encabezado:** a la izquierda el **logo de la empresa** (altura 0.85 cm) o, sin logo, el nombre de la empresa en
  texto; a la derecha "Memoria de cálculo Nº ..." y el proyecto. Sin nada de COTA CERO. Quitar los
  `TODO(perfil de empresa)`.
- **Pie:** izquierda el texto `pie_formateado` (vacío = nada), derecha "Página x de y", y debajo, en gris pequeño,
  "Calculado con ZeroSlope <versión>" si `mostrar_zeroslope`.
- **Portada:** logo de la empresa (hasta 8 cm de ancho y 3 cm de alto, sin deformar) arriba a la izquierda; logo del
  cliente (hasta 4.5 cm x 2.5 cm) arriba a la derecha si existe; datos de la empresa (dirección, teléfono, correo, web)
  en gris pequeño bajo el logo si existen; tabla de datos del proyecto; banner NO CUMPLE si corresponde; **bloque de
  firmas** con tres líneas (Elaborado por, Revisado por, Aprobado por) con nombre, título y registro cuando existan;
  **tabla de revisiones** con las filas del proyecto.
- **Sección 1:** "Objeto y alcance" usa `memoria["alcance"]` si existe (texto libre: líneas en blanco separan párrafos;
  líneas que empiezan con "- " forman una lista); si es `None`, el texto base actual.
- **Lista de figuras y tablas** tras el índice si `incluir_listas`.
- **Figuras:** a todo el ancho de la columna (`\linewidth`), sin recuadros que las reduzcan. (El texto interior se
  hace legible en `figuras.py`, ver abajo.)
- **Sección "Limitaciones y responsabilidad del profesional"** (antes de las conclusiones) si `incluir_limitaciones`.
  Texto base **solo con hechos del programa**: superficies circulares; Fellenius y Bishop simplificado; sin grieta de
  tracción ni refuerzos; sismo pseudo-estático con el kh de la norma elegida (y en la CE.020 definido por el
  profesional); cargas de servicio sin sismo; agua recortada a la superficie; los resultados dependen de la
  geometría y parámetros ingresados; la verificación y el uso de los resultados son responsabilidad del profesional
  que firma. Sin frases legales inventadas.
- **Conclusiones:** al final de la sección 6 se agrega "Observaciones del profesional" con `memoria["observaciones"]`
  si no está vacío.
- **Adjuntos:** capítulo "Anexo - Documentos adjuntos" con cada imagen a ancho de página y su leyenda ("Figura A1: ...")
  si `incluir_adjuntos` y hay adjuntos.
- **Tabla de dovelas** del crítico de Bishop: en el nivel completo pasa a un **anexo en horizontal**
  (`pdflscape` o `lscape`, verificar que esté en la caché de Tectonic; si no, `geometry` con `landscape` por página),
  letra `\scriptsize`, de modo que las 12 columnas se lean; en la sección 5 queda la tabla de totales.
- Todo texto del usuario pasa por `tx` (escape de LaTeX) y los saltos de línea se convierten en párrafos.

## Cambios en `gui/figuras.py`
El texto de las figuras sale hoy diminuto en el PDF (~5 pt). Los lienzos reciben un **factor de escala de texto**
(`escala_texto`, por omisión 1.0 en pantalla y 1.7 en las figuras de la memoria) que agranda etiquetas, leyenda,
cotas, ejes y recuadros, y el encuadre usa el arco de falla sin el centro (ya hecho). Objetivo: texto >= 7 pt al
ancho de la columna. Comprobar mirando las páginas.

## Interfaz: pestaña Memoria con subpestañas
Cuatro subpestañas (una sola ventana, sin diálogos nuevos aparte de los de archivo):
1. **Empresa:** datos de la empresa, logo (botón **Elegir logo...** con `mensajes.abrir`, vista previa de 160 x 80,
   **Quitar**), color de acento (muestras de `PALETA_ACENTO` más campo hexadecimal validado con `validar_color`; el
   error se muestra en la barra de estado de la pestaña), pie de página con una ayuda corta de las variables, casilla
   "Calculado con ZeroSlope", papel A4/Carta. Se guarda **al instante** en `perfil.json` (no es parte del proyecto: no
   marca el proyecto como modificado ni entra en deshacer).
2. **Documento:** los campos actuales (código, número, revisión, plano, título, registro, revisor), logo del cliente
   (elegir, vista previa, quitar) y la tabla de **revisiones** editable (agregar, borrar, editar celdas).
3. **Textos y adjuntos:** cuadro de texto de "Objeto y alcance" (con el texto base cargado y **Restaurar texto base**),
   cuadro de "Observaciones y conclusiones del profesional", y la lista de **adjuntos** (agregar imagen con título,
   renombrar, subir, bajar, quitar) con vista previa.
4. **Contenido y generación:** nivel (completo o resumido), casillas (mapa de FS, tabla de dovelas, lista de figuras y
   tablas, limitaciones, adjuntos), papel de esta memoria (por omisión el del perfil) y **Generar memoria** (como hoy).
Los cambios de proyecto van por `documento.editar` (fusionando ediciones de texto consecutivas). Todo respeta el
tema claro/oscuro y las unidades. Los diálogos de archivo son sustituibles en pruebas.

## Tareas (un commit por tarea)

**T1. `perfil.py`** (`tests/test_perfil.py`): ida y vuelta, archivo ausente y dañado (devuelve el perfil por omisión),
`validar_color` (acepta `#3A3F44`, normaliza `#3a3f44`, rechaza `rojo`, `#12345` y un color muy claro como `#DDDDDD`;
todos los de la paleta pasan), `pie_formateado` (variables, desconocida intacta, vacío), `importar_logo` (PNG válido,
JPG, demasiado pequeño, no imagen, > 8 MB, SVG sin convertidor; el resultado es PNG con alfa y <= 2000 px),
`quitar_logo`. Pruebas con `tmp_path`, nunca con la carpeta real. Declarar Pillow en `pyproject.toml`.

**T2. Datos de `Proyecto.memoria` y operaciones** (`tests/test_proyecto_memoria.py`): valores por omisión,
compatibilidad con `.talud` antiguos, ida y vuelta JSON con logo y adjuntos, límites (1600 px, 8 MB, 12 revisiones,
imagen inválida), cada operación es atómica, editar `memoria` no invalida el resultado, deshacer/rehacer; ejemplo con
los nombres nuevos.

**T3. Preámbulo, encabezado, pie y portada parametrizados** (`tests/test_memoria_perfil.py`): el `.tex` con un perfil
contiene el color elegido, `letterpaper` o `a4paper`, el logo de la empresa en el encabezado y la portada (o el nombre
en texto si no hay logo), el pie con variables sustituidas, la línea de ZeroSlope solo si está activa, el logo del
cliente, el bloque de firmas y la tabla de revisiones; **no** contiene "COTA CERO", "08FE75" ni "05B957"; compila con
cada color de `PALETA_ACENTO` (una compilación real con Tectonic por color es lenta: compilar de verdad solo tres, y
para el resto comprobar el `.tex`); un PDF real en Carta mide 612 x 792 pt y en A4 595 x 842 (aprox., con pymupdf).
Se salta lo que requiera Tectonic si no está.

**T4. Contenido: textos, listas, limitaciones, adjuntos y anexo de dovelas** (`tests/test_memoria_contenido.py`):
alcance editable (y texto base cuando es `None`), conversión de saltos de línea y listas, escape de caracteres
especiales del usuario (`& % $ # _ { } ~ ^ \`), observaciones en la sección 6, lista de figuras y tablas según
opción, sección de limitaciones según opción con los hechos listados (sin texto legal), adjuntos con leyendas
"Figura A1", anexo en horizontal de dovelas con 12 columnas y totales, y que el resumido no trae la tabla completa. Un
PDF real de punta a punta compila y su texto (pymupdf) contiene el nombre de la empresa, la línea de ZeroSlope y las
leyendas de los adjuntos.

**T5. Figuras legibles** (`gui/figuras.py` y lienzos; `tests/test_gui_figuras.py` ampliado): `escala_texto` en los
lienzos (pantalla 1.0, memoria 1.7), efecto verificado (el ancho de texto de una etiqueta medida crece con la escala),
las figuras siguen saliendo en tema claro y sin marca de agua, y los tamaños de PNG no cambian. Revisar con Read una
figura del círculo crítico y una del mapa de FS dentro del PDF real.

**T6. Pestaña Memoria en cuatro subpestañas** (`gui/pestana_memoria.py` y módulos auxiliares si hace falta partirla):
según la sección de interfaz. Pruebas de humo (con `perfil` apuntando a `tmp_path` y diálogos sustituidos): elegir
logo guarda `perfil/logo.png` y lo muestra; color inválido muestra el error y no cambia el perfil; el perfil se
guarda al instante y no marca el proyecto como modificado; editar textos, revisiones y adjuntos cambia el proyecto
(deshacer lo revierte); restaurar el texto base; **Generar memoria** con un perfil de prueba produce un PDF que
contiene el nombre de la empresa; las subpestañas existen y siguen el tema.

**T7. Ejemplo, autoprueba, manual y PDF propios.**
- `docs/fuentes/memoria_ejemplo.py`: genera `docs/Memoria_ejemplo.pdf` con un perfil ficticio ("Estudio Geotécnico
  Ejemplo S.A.", logo monograma generado con Pillow, acento Grafito, pie con variables, Carta o A4 a elección,
  un adjunto de ejemplo y un par de textos), **sin tocar el perfil real del usuario**; copiar a `taludes/ayuda/`.
- La autoprueba genera la memoria con un perfil por omisión inyectado (no toca el real).
- `docs/fuentes/latex_doc.py` y los PDF propios (validación, revisión normativa, manual): siguen con "COTA CERO
  INGENIERÍA" como autora y el mismo estilo sobrio; construir con un `PerfilEmpresa` explícito de COTA CERO (nombre,
  pie con derechos, acento Grafito, logo mono de ZeroSlope, `mostrar_zeroslope=False`) para que no dependan del perfil
  del usuario ni queden rotos por los cambios.
- Manual: capítulo nuevo "Personalice su memoria" con capturas de las cuatro subpestañas y una página de ejemplo.
- Regenerar todo con `generar_ayuda.py` y **mirar con Read** las páginas del ejemplo: portada con logo propio y firmas,
  encabezado y pie, figuras legibles, anexo horizontal de dovelas, adjunto, lista de figuras y tablas, limitaciones;
  sin verde, sin "COTA CERO", sin texto cortado.

**T8. Cierre.** Capturas de las cuatro subpestañas (claro y una en oscuro) en `docs/validacion/memoria_*.png` (script
`docs/fuentes/captura_memoria.py`) revisadas con Read. Actualizar `CLAUDE.md` (fila "Memoria adaptable" lista para
revisión sobre la rama `fase9-pulido`, mapa de archivos nuevos, comandos, número de pruebas y quitar los pendientes
resueltos de la memoria). Suite completa en verde.

## Fuera de alcance
Exportar a Word; fuentes tipográficas elegibles; plantillas con varias portadas; vista previa PDF dentro del programa;
idiomas distintos del español; Janbu y Morgenstern-Price; instalador y licencias. Si el plan choca con la realidad del
código, resolver con el criterio más simple y anotarlo como "ruling" (qué y por qué) en el reporte final.

## Review Focus
La memoria del usuario sin ningún rastro de COTA CERO ni verde; el perfil real del usuario nunca se toca en pruebas ni
en scripts de ejemplo; el perfil no marca el proyecto como modificado; las imágenes del usuario validadas y acotadas
(sin archivos gigantes dentro del `.talud`); texto del usuario siempre escapado; la memoria sigue sin recalcular; el
motor intacto (`git diff main -- taludes/motor` vacío); todos los PDF compilan en Carta y A4.
