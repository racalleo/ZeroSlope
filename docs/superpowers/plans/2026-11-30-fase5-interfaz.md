# Fase 5 - Interfaz: ventana, Proyecto, Geometría y Materiales

Rama `fase5-interfaz` (sale de `fase4-normas`). Un solo subagente Sonnet ejecuta todo con TDD y hace un commit por tarea
(en español, con la línea `Co-Authored-By`). Respuestas y textos de la interfaz en español. No adelantar la fase 6
(Sismo, Análisis, Resultados, Memoria): esas pestañas **no se crean todavía**.

Reglas fijas (CLAUDE.md): MKS, marca COTA CERO (verde #08FE75 con negro, bordes #05B957, nunca " · " como separador,
usar " - "), una sola ventana con pestañas, el motor `taludes/motor/` no se toca ni importa Qt.
Trampas Qt (CLAUDE.md de `..\Beam_Design_py`, sección "Trucos y trampas"): tema claro forzado, capturas con
`WA_DontShowOnScreen` + `grab()`, **nunca** `QT_QPA_PLATFORM=offscreen`. PySide6 6.12 ya está instalado.

## Arquitectura

Dos capas sin Qt (se prueban con pytest puro) y una capa Qt delgada:

| Archivo | Qt | Contenido |
|---|---|---|
| `taludes/version.py` | no | `PRODUCTO="ZeroSlope"` (provisional), `PROGRAMA`, `VERSION="0.5.0"`, `EMPRESA="COTA CERO INGENIERÍA"`, `EXTENSION=".talud"` |
| `taludes/proyecto.py` | no | `Proyecto` mutable + JSON + `a_modelo()` + `proyecto_ejemplo()` |
| `taludes/documento.py` | no | `Documento`: proyecto + deshacer/rehacer + observadores + ruta + modificado |
| `taludes/gui/vista.py` | no | `Vista`: transformación mundo <-> pantalla, zoom, ajuste |
| `taludes/gui/*.py` | sí | ventana, pestañas, lienzo, tablas (ver tareas) |
| `main.py` | sí | `python main.py` |

### `Proyecto` (taludes/proyecto.py)

Dataclass mutable con listas de listas (JSON directo). Campos:

```
datos: dict  # proyecto, ubicacion, cliente, calculista, fecha, notas  (todos str, "" por defecto)
pais: str = "Ecuador"           # "Ecuador" | "Colombia" | "Perú" | "Otro"
norma: str = "NEC"              # clave de NORMAS: "NEC"|"NSR-10"|"CE.020"|"Personalizada"
condicion: str = "permanente"   # "permanente" | "temporal"
superficie: list[list[float]]   # [[x, y], ...] x creciente, >= 2 puntos
contactos: list[list[list[float]]]   # de arriba hacia abajo
nivel_freatico: list[list[float]] | None
y_fondo: float
materiales: list[MaterialDatos]      # biblioteca
asignacion: list[int]                # índice en `materiales` de cada estrato; len == len(contactos) + 1
cargas_puntuales: list[dict]         # {"x","P","factor"}
cargas_distribuidas: list[dict]      # {"x_ini","x_fin","q","factor"}
gamma_w: float = 1.0
```

`MaterialDatos`: dataclass mutable `nombre, gamma_nat, gamma_sat, c, phi, color` (color hex para el dibujo).

Métodos:
- `a_dict() -> dict` / `Proyecto.desde_dict(d)`; `"formato": 1` en el dict. `desde_dict` rechaza formato
  desconocido con `ValueError` en español.
- `guardar(ruta)` / `Proyecto.abrir(ruta)`: JSON UTF-8, `indent=2`, `ensure_ascii=False`.
- `a_modelo() -> Modelo`: construye el `Modelo` del motor (materiales = `[materiales[i] for i in asignacion]`).
  Deja pasar los `ValueError` del motor (ya están en español).
- `problemas() -> list[str]`: no lanza; devuelve los mensajes de validación (intenta `a_modelo()` y captura
  `ValueError`; además avisa si `len(asignacion) != len(contactos)+1` o un índice no existe). Lista vacía = válido.
- `copia() -> Proyecto` (profunda).

Operaciones de edición (todas validan y devuelven nada; lanzan `ValueError` en español si no se puede). `ref` es
`("superficie",)`, `("contacto", k)` (k desde 0) o `("freatico",)`:
- `linea(ref) -> list[list[float]]` (la lista viva; `ValueError` si no existe).
- `mover_punto(ref, i, x, y)`: ajusta `x` para quedar entre los vecinos con separación mínima `SEP_X = 0.01` m.
  Los **extremos** (i = 0 o último) de contactos y nivel freático tienen x bloqueado (se ignora el x recibido). Si se
  mueve el x de un extremo de la **superficie**, los extremos de contactos y freático lo siguen.
- `insertar_punto(ref, i, x, y)`: inserta antes del índice i; x debe quedar estrictamente entre vecinos (`ValueError`
  si no). No se puede insertar fuera de los extremos (el ancho del modelo lo fija la superficie).
- `borrar_punto(ref, i)`: mínimo 2 puntos (`ValueError` si quedarían menos).
- `poner_superficie(puntos)`: reemplaza la superficie; ajusta los extremos de contactos y freático al nuevo ancho
  (primer x = x_min, último x = x_max, conservando y) y `y_fondo` si queda por encima del punto más bajo (`y_fondo =
  minimo_y - 2.0`).
- `agregar_contacto(puntos) -> int`: estira los extremos al ancho de la superficie, lo inserta ordenado por la altura
  media (de mayor a menor, evaluada en los x de sus vértices) y devuelve su índice k. El estrato que divide queda con
  el mismo material en las dos partes (duplica ese índice en `asignacion` en la posición correcta).
- `borrar_contacto(k)`: une los estratos k y k+1 (`asignacion` conserva el de arriba, índice k).
- `poner_freatico(puntos | None)`: igual que contacto en los extremos.
- `agregar_material(m) -> int`, `borrar_material(i)` (`ValueError` si algún estrato lo usa o es el último),
  `asignar_material(estrato, i)`.
- `agregar_carga_puntual/distribuida(...)`, `borrar_carga_puntual(i)`, `borrar_carga_distribuida(i)`.
- `estrato_en(x, y) -> int | None`: índice del estrato que contiene el punto (usa `contacto_recortado` de `Modelo`,
  o su equivalente directo sobre las polilíneas; `None` fuera del terreno o bajo `y_fondo`).

`proyecto_ejemplo() -> Proyecto`: superficie `[[0,10],[12,10],[27,0],[45,0]]`; contacto único
`[[0,6],[45,-2]]`; freático `[[0,4],[45,-1]]`; `y_fondo = -10`; materiales
`Relleno (1.80, 1.95, c 1.0, φ 25, #d9c27a)` y `Arcilla (1.75, 1.90, c 2.0, φ 20, #b08a6a)`; `asignacion=[0,1]`;
sin cargas; norma NEC, permanente; datos con proyecto "Talud de ejemplo".

### `Documento` (taludes/documento.py)

```
class Documento:
    proyecto: Proyecto; ruta: str | None; modificado: bool
    def suscribir(fn)            # fn() se llama tras cada cambio, deshacer, rehacer, nuevo y abrir
    def editar(descripcion, fn)  # copia el estado, ejecuta fn(proyecto); si lanza, restaura y re-lanza; si no, apila deshacer,
                                 # vacía rehacer, marca modificado y notifica
    def deshacer() / rehacer()   # devuelven bool; límite de 100 pasos
    def puede_deshacer / puede_rehacer; def nombre_deshacer -> str | None
    def nuevo(); def abrir(ruta); def guardar(ruta=None)   # guardar sin ruta usa la actual; ValueError si no hay
```
`editar` con la misma descripción repetida y marcada `fusionar=True` (arrastre de un punto) reemplaza el último paso en
vez de apilar otro: parámetro `fusionar: bool = False` que fusiona solo si la entrada anterior tiene la misma
descripción y no hubo otra operación en medio. Un arrastre completo = un solo paso de deshacer.

### `Vista` (taludes/gui/vista.py, sin Qt)

`Vista(ancho, alto)` con `escala` (px/m), `x0`, `y0` (mundo en la esquina inferior izquierda). `a_pantalla(x, y)`,
`a_mundo(px, py)` (eje y invertido), `zoom(px, py, factor)` (mantiene fijo el punto bajo el cursor; escala limitada a
[0.5, 2000] px/m), `desplazar(dpx, dpy)`, `ajustar(x_min, y_min, x_max, y_max, margen=40)`, `redimensionar(ancho, alto)`.
`ajustar_a_grilla(v, paso)` función libre: `round(v/paso)*paso`.

## Tareas (un commit por tarea)

**T1. Base: versión, recursos y proyecto vacío de GUI.**
Crear `taludes/version.py`. Crear `taludes/gui/` con `__init__.py` vacío. **Copiar y adaptar** de
`..\Beam_Design_py\beam_design\gui\`: `qtk.py`, `estilo.py`, `marca.py`, `recursos/` (solo `logo_cota_cero.png`,
`icono.ico`, `icono.png`, `isotipo.png`, `marca_agua.png`, `logo_vectorial.json`) e `iconos/` (`check.svg`,
`check_negro.svg`, `flecha.svg`). En `marca.py`: imports a `taludes.version`, sin `zerobeam.ico` (usar `icono.ico`),
textos de producto de ZeroSlope, quitar las URLs de ZeroBeam que no apliquen (dejar Instagram de la empresa; sin
encuesta ni descargas), "Acerca de" y pantalla de inicio con el producto nuevo. Prueba: `test_version.py` mínima y que
`marca.derechos()` contenga "COTA CERO INGENIERÍA" y no contenga " · ".

**T2. `Proyecto`: datos, JSON y `a_modelo()`** (`tests/test_proyecto.py`).
Pruebas: ida y vuelta `a_dict`/`desde_dict` del ejemplo (igualdad); `guardar`/`abrir` en `tmp_path`; formato
desconocido lanza; `proyecto_ejemplo().a_modelo()` devuelve `Modelo` con 2 materiales y 1 contacto, y
`problemas() == []`; `buscar(modelo, grilla_propuesta(modelo), ...)` con los valores por omisión devuelve un crítico
con `fs` finito > 0 (prueba de humo del enlace entre capas; lee `busqueda.py` para las firmas reales);
`problemas()` detecta: asignación de longitud incorrecta, dos contactos que se cruzan, `y_fondo` sobre el terreno.

**T3. Operaciones de edición de `Proyecto`** (`tests/test_proyecto_edicion.py`).
Una prueba por operación y por cada `ValueError` descrita arriba, más: mover el extremo derecho de la superficie
arrastra los extremos de contactos y freático; mover vértice interior fuera de los vecinos queda recortado a
`vecino ± 0.01`; `agregar_contacto` ordena por altura y duplica el material (ejemplo + contacto nuevo por encima del
actual -> `asignacion == [0, 0, 1]`; por debajo -> `[0, 1, 1]`); `borrar_contacto(0)` en el ejemplo deja `asignacion
== [0]`; `borrar_material` usado lanza; `estrato_en(5, 8) == 0` y `estrato_en(40, -5) == 1`, `estrato_en(40, 5) is
None`, `estrato_en(5, -20) is None`.

**T4. `Documento`** (`tests/test_documento.py`).
Deshacer/rehacer restauran el estado exacto (compara `a_dict`); `editar` que lanza deja el estado intacto y no apila;
`fusionar=True` junta 5 movimientos en un paso; rehacer se vacía tras una edición nueva; `modificado` pasa a False al
guardar y a True al editar; `nuevo()` deja un proyecto limpio (superficie plana de 2 puntos `[[0,5],[30,5]]`, un
material "Suelo 1" 1.80/1.90, c 0, φ 30, `y_fondo=0`) y limpia el historial; observadores se llaman una vez por
operación y dejan de llamarse al desuscribirse.

**T5. `Vista`** (`tests/test_vista.py`). Ida y vuelta pantalla/mundo; el punto bajo el cursor no se mueve al hacer
`zoom`; límites de escala; `ajustar` deja todo el recuadro visible y centrado con el margen.

**T6. Ventana principal.** `taludes/gui/app.py` y `main.py` (raíz). Adaptar `App`, `Pestanas`, `crear_aplicacion`,
`main` de ZeroBeam `gui/app.py` (líneas 80-135 y 956-983, y la parte de menú 136-185): `QMainWindow` con `QTabWidget`
(pestañas **Proyecto**, **Geometría**, **Materiales** por ahora), barra de menú **Archivo** (Nuevo Ctrl+N, Abrir
Ctrl+O, Guardar Ctrl+S, Guardar como, Salir), **Editar** (Deshacer Ctrl+Z, Rehacer Ctrl+Y, con el nombre de la
operación en el texto y deshabilitados si no hay), **Ayuda** (Acerca de). Pie con `PieDerechos` y barra de estado.
Título: `ZeroSlope - <nombre del archivo o "Sin título">` con `*` si hay cambios. Al cerrar o hacer Nuevo/Abrir con
cambios sin guardar, preguntar con `qtk.mensajes.askyesno`. Al abrir el programa carga `proyecto_ejemplo()`.
Archivos con filtro `Talud (*.talud)`. Cada pestaña es una clase que recibe el `Documento` y se suscribe para
refrescarse (se evita el bucle: los widgets no reaccionan a sus propios cambios si el valor es igual).
Prueba de humo `tests/test_gui_humo.py` (fixture de sesión que crea la `QApplication` con `crear_aplicacion()`; la
ventana usa `setAttribute(WA_DontShowOnScreen)`): se crea la ventana, hay 3 pestañas con esos nombres, el título
cambia con `*` tras una edición del documento y vuelve sin `*` tras guardar, deshacer deshabilita su acción.

**T7. Pestaña Proyecto** (`gui/pestana_proyecto.py`). Grupos con `estilo.grupo`: "Datos del proyecto" (proyecto,
ubicación, cliente, calculista, fecha, notas), "Norma y condición" (país -> lista de normas: Ecuador: NEC,
Personalizada; Colombia: NSR-10, Personalizada; Perú: CE.020, Personalizada; Otro: Personalizada; `norma` guarda la
clave de `NORMAS`; condición Permanente / Temporal), "Unidades" (etiqueta informativa: "m, tonf/m, tonf/m³, tonf/m²,
grados. γ_w = 1.0 tonf/m³"). Cada cambio llama a `documento.editar` (fusionando ediciones de texto consecutivas del
mismo campo). Prueba en `test_gui_humo.py`: escribir en un campo cambia `documento.proyecto.datos`, cambiar el país
ajusta la lista de normas y deja la norma en una válida.

**T8. Lienzo de geometría y herramientas** (`gui/lienzo_talud.py`). Usa `qtk.Lienzo` (extender copiando en `qtk.py`
lo mínimo que falte: rueda del mouse y botón central; eventos `<MouseWheel>`, `<ButtonPress-2>`, `<B2-Motion>`,
`<Key>`; que el lienzo reciba foco de teclado). Clase `LienzoTalud(Lienzo)` con `documento`, `vista` y herramienta
activa. Dibuja: cuadrícula suave con el paso, ejes y cotas en los bordes, estratos rellenos con el color de su material
(polígonos de franja entre contactos recortados, de arriba a abajo, hasta `y_fondo`), superficie en trazo negro grueso,
contactos en gris oscuro, nivel freático en azul discontinuo con el símbolo de agua (usar #1f6fb2; nada azul marino en
la interfaz, solo en este dibujo técnico), vértices como cuadritos (el seleccionado en verde #08FE75 con borde #05B957),
flechas de cargas puntuales y bloques con flechas para las distribuidas, y la marca de agua de `qtk`. Si
`proyecto.problemas()` no está vacío, mostrar el primer mensaje en un recuadro rojo suave sobre el lienzo (sin
bloquear el dibujo; el dibujo omite lo que no pueda pintar).

Herramientas (botones en una barra sobre el lienzo, con texto, no íconos genéricos):
`Seleccionar`, `Superficie`, `Contacto`, `Nivel freático`, `Carga puntual`, `Carga distribuida`.
- **Seleccionar:** clic en un vértice lo selecciona y arrastrarlo lo mueve (con ajuste a la grilla si está activo;
  un solo paso de deshacer por arrastre, con `fusionar=True`); clic en una línea sin tocar vértice selecciona la línea
  (tolerancia 6 px); doble clic sobre un segmento de la línea seleccionada inserta un vértice ahí; `Supr` borra el
  vértice seleccionado; clic en estrato vacío selecciona el estrato (lo usa Materiales); clic en una carga la
  selecciona y se arrastra por x.
- **Superficie / Contacto / Nivel freático:** cada clic agrega un punto (con ajuste), se muestra la línea provisional
  con el cursor; `Enter` o doble clic termina; `Esc` o clic derecho cancela; un punto con x <= el anterior se rechaza
  con mensaje en la barra de estado. Al terminar llama a `poner_superficie` / `agregar_contacto` /
  `poner_freatico`. `poner_superficie` sobre una superficie existente pide confirmación.
- **Carga puntual:** clic coloca `P = 10.0` tonf/m en x (se edita en la tabla). **Carga distribuida:** dos clics
  dan `x_ini`, `x_fin`, `q = 5.0` tonf/m² (se edita en la tabla).
- Zoom con la rueda (centrado en el cursor), desplazamiento con botón central, botón "Ajustar vista".
- Barra de estado del lienzo: coordenadas del cursor `x = 12.50 m   y = 3.00 m`, casilla "Ajustar a grilla" y campo
  "Paso" (0.5 por defecto), botón "Ajustar vista".
- Señal/callback `al_seleccionar(ref, indice)` para que la tabla se sincronice.
La lógica de selección y de creación se separa en funciones puras (sin Qt) en el mismo archivo o en
`gui/herramientas.py` para probarlas: `punto_mas_cercano(proyecto, vista, px, py, tol)` y
`segmento_mas_cercano(...)`, probadas en `tests/test_herramientas.py` con proyectos y `Vista` conocidos.

**T9. Pestaña Geometría** (`gui/pestana_geometria.py`). A la izquierda un panel con `estilo.columna_izquierda`:
1. Grupo "Línea": combo con "Superficie", "Contacto 1..n", "Nivel freático"; botones **Agregar punto**, **Insertar
   antes**, **Borrar punto**, **Borrar línea** (solo contactos y freático).
2. Tabla de puntos (`QTableWidget`, columnas `#`, `x (m)`, `y (m)`, editable; los x de los extremos de contactos y
   freático aparecen bloqueados en gris). Editar una celda llama a `mover_punto` (los `ValueError` se muestran en la
   barra de estado y la celda vuelve a su valor). La fila seleccionada se resalta en el lienzo y viceversa.
3. Grupo "Modelo": campo `y_fondo` y `γ_w`.
4. Grupo "Cargas": dos tablas editables (puntuales: x, P, factor; distribuidas: x_ini, x_fin, q, factor) con botones
   Agregar / Borrar.
A la derecha, `LienzoTalud` dentro de `estilo.tarjeta`. Todo sincronizado en los dos sentidos vía `Documento`
(refrescar tablas al cambiar el documento sin disparar nuevas ediciones: usar un indicador `_refrescando`).
Pruebas en `test_gui_humo.py`: editar una celda de la tabla cambia el proyecto; mover un punto por API del documento
actualiza la tabla; elegir "Contacto 1" muestra 2 puntos del ejemplo.

**T10. Pestaña Materiales** (`gui/pestana_materiales.py`). A la izquierda: tabla de materiales editable (nombre,
γ_nat, γ_sat, c', φ', color con botón de selector `QColorDialog`) con Agregar / Borrar, y debajo el grupo "Estratos"
con una fila por estrato (de arriba hacia abajo: "Estrato 1", ...) y un combo para elegir su material de la
biblioteca. A la derecha, un lienzo de solo lectura (reutiliza el dibujo de estratos de `LienzoTalud` sin
herramientas de edición; extraer el dibujo a una función/clase base compartida) donde un clic sobre un estrato lo
selecciona (resaltado con borde #05B957 y su combo enfocado). Validar en los campos: γ > 0, c >= 0, 0 <= φ < 90
(mensaje en la barra de estado y se conserva el valor anterior). Pruebas de humo: cambiar el material de un estrato
cambia `asignacion`; borrar un material en uso se rechaza con mensaje; el clic simulado en un estrato (por
`estrato_en`) selecciona la fila.

**T11. Capturas y cierre.** `docs/fuentes/captura_fase5.py` (matplotlib no; Qt con `WA_DontShowOnScreen` y
`grab().save(...)`): genera `docs/validacion/fase5_proyecto.png`, `fase5_geometria.png`, `fase5_materiales.png` con el
ejemplo cargado y la ventana a 1400 x 850. Verificar mirando las PNG con Read: sin textos cortados, colores de marca,
sin " · ". Actualizar `CLAUDE.md`: tabla de fases (fase 5 "Lista para revisión del autor, rama `fase5-interfaz`",
fase 6 "siguiente"), comando `python main.py`, mapa de archivos de la interfaz (una tabla corta) y el número de
pruebas. Suite completa en verde (`python -m pytest -q`).

## Fuera de alcance (no hacer)
Pestañas Sismo, Análisis, Resultados y Memoria; ejecución de cálculos desde la ventana; hilos; instalador;
exportar PNG desde la interfaz; ayuda de kh. Si el plan choca con la realidad del código, resolver con el criterio
más simple y anotarlo como "ruling" en el reporte final (qué, por qué).

## Review Focus (para el autor y para Opus)
Sincronización tabla <-> dibujo sin bucles; un arrastre = un paso de deshacer; el proyecto nunca queda inválido por una
operación que lance (rollback); extremos de contactos y freático siguen a la superficie; ningún " · " ni azul marino
en la interfaz; el motor intacto (`git diff main -- taludes/motor` vacío salvo lo de la fase 4).
