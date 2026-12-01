# Fase 6 - Interfaz: Sismo, Análisis y Resultados

Rama `fase6-analisis` (sale de `main`). Un solo subagente Sonnet la ejecuta con TDD y un commit por tarea (en español,
con la línea `Co-Authored-By`). Textos de la interfaz en español. No adelantar la fase 7 (Memoria PDF): la pestaña
**Memoria no se crea todavía**.

Reglas fijas: MKS, marca COTA CERO (verde #08FE75 con negro, bordes #05B957, nunca " · " como separador, usar " - ";
sin azul marino salvo el agua del dibujo técnico), una sola ventana con pestañas, el motor `taludes/motor/` **no se
toca** y no importa Qt. Trampas Qt: nunca `QT_QPA_PLATFORM=offscreen`; capturas con `WA_DontShowOnScreen` + `grab()`.
Base: lo hecho en la fase 5 (`taludes/proyecto.py`, `documento.py`, `gui/`). Lee `CLAUDE.md` (mapa del motor) y los
docstrings de `taludes/motor/busqueda.py`, `analisis.py` y `normas/` antes de empezar: las firmas reales mandan.

## Decisiones de diseño (ya tomadas)

- **Condiciones evaluadas:** siempre **estática** (kh = 0) y **pseudo-estática** (kh de la norma, con `kv` del usuario).
  Cada una hace su propia búsqueda (el crítico puede cambiar). El crítico se reporta por método (Fellenius y Bishop).
- **Mínimos de la norma:** `NORMAS[norma].fs_minimos(condicion, datos)` da `estatico` y `pseudoestatico`; se verifica
  con `verificar(fs, minimo)`.
- **Cálculo en un hilo** (`QThread`) con barra de avance y botón **Cancelar**; el motor ya acepta `progreso(fraccion)
  -> bool`. El hilo no toca widgets: solo emite señales.
- **Los resultados no se guardan en el archivo.** Viven en `Documento.resultado` y se invalidan (`None`) con cualquier
  cambio del proyecto, deshacer, rehacer, nuevo o abrir. Las pestañas muestran "Resultados desactualizados: calcule de
  nuevo" cuando no hay resultado.
- **Sin mecanismo de falla:** si un FS >= 100 (terreno plano da ~1e15) se muestra "> 100 (sin mecanismo de falla)" y
  cuenta como cumple. Si el FS es `None`, "sin resultado".
- **Redondeo al mostrar:** FS con 3 decimales, kh con 4, longitudes y tonf con 3, ángulos con 2. Nunca mostrar
  notación científica ni más cifras de las necesarias.
- Los campos de las normas se generan desde `norma.campos()` (lista -> combo con `etiquetas`; número -> campo con
  unidad, `minimo`, `maximo`, `defecto`, `ayuda`). Los textos se **convierten a número** antes de pasarlos a la
  norma; un texto no numérico muestra el error en la pestaña, no una excepción.
- Mínimo de K_ST/a_max según el material (NSR-10): mostrarlo en la pestaña Sismo como ayuda junto al campo de la
  relación, tomado de la norma (si la norma no lo expone, añadir en `Campo.ayuda` o un método de solo lectura en el
  módulo de normas SIN cambiar ningún valor normativo; anotar el cambio como ruling).

## Datos nuevos en `Proyecto` (persisten en el `.talud`, formato 1 compatible hacia atrás)

```
sismo: dict       # {"datos": {clave_campo: valor}, "kv": 0.0}; datos vacío = defectos de la norma
analisis: dict    # {
                  #   "modo": "busqueda" | "circulo",
                  #   "circulo": {"xc","yc","R"} | None,
                  #   "grilla": {"x_min","x_max","y_min","y_max","nx","ny"} | None,   # None = propuesta automática
                  #   "tangencias": {"y_min","y_max","pasos"} | None,                  # None = propuesta automática
                  #   "n_dovelas": 30, "variante": "clasica", "profundidad_min": 0.5, "peso_min": 0.0,
                  #   "refinar": True }
```
`desde_dict` acepta archivos sin estas claves (usa los valores por omisión). `problemas()` no cambia. Operaciones
nuevas, atómicas como las de la fase 5: `poner_sismo_dato(clave, valor)`, `poner_kv(kv)`, `poner_analisis(**campos)`.
Al cambiar la norma, `sismo["datos"]` se vacía (se hace en la operación que ya cambia la norma).

## Capa de cálculo sin Qt (`taludes/calculo.py`)

```
@dataclass(frozen=True)
class ResultadoCondicion:
    nombre: str                      # "estatico" | "pseudoestatico"
    kh: float; kv: float
    minimo: float
    busqueda: ResultadoBusqueda | None   # modo búsqueda
    analisis: AnalisisCirculo | None     # modo círculo definido
    verificacion_fellenius: Verificacion
    verificacion_bishop: Verificacion
    # propiedades de conveniencia: critico_fellenius, critico_bishop (AnalisisCirculo | None), avisos (tuple[Aviso])

@dataclass(frozen=True)
class ResultadoCalculo:
    modelo: Modelo
    norma: str; condicion: str
    coeficiente: CoeficienteSismico      # kh con sus pasos y citas
    minimos: FsMinimos
    estatico: ResultadoCondicion
    pseudoestatico: ResultadoCondicion
    cancelado: bool
    avisos: tuple[str, ...]              # avisos del motor + de la capa (texto en español, sin duplicados)

def configurar(proyecto) -> Configuracion      # valida y arma Modelo, norma, kh, grilla, tangencias, opciones;
                                               # ValueError en español si algo falta o es inválido
def ejecutar(proyecto, progreso: Callable[[float], bool] | None = None) -> ResultadoCalculo
```
`ejecutar` hace dos pasadas (la estática ocupa la primera mitad del progreso y la pseudo-estática la segunda; si
`progreso` devuelve False, para y devuelve lo calculado con `cancelado=True`). Modo `circulo`: `analizar_circulo`
(con `circulo_por_punto` si el usuario da un punto, no necesario en esta fase: solo centro y radio). Modo `busqueda`:
`buscar` con `grilla_propuesta(modelo)` cuando `grilla`/`tangencias` son `None`.

`taludes/formato.py` (sin Qt): `fs_texto(fs) -> str` (reglas de arriba), `num(v, dec)` con coma/punto según se quiera
(usar punto), `estado_color(estado) -> (texto, fondo)` con los colores de `qtk.COLOR_FILA` (cumple verde, no cumple
rojo, inestable rojo, sin resultado gris).

## Tareas (un commit por tarea)

**T1. Datos nuevos de `Proyecto`** (`tests/test_proyecto_fase6.py`): ida y vuelta JSON con `sismo` y `analisis`;
abrir un `.talud` de la fase 5 (sin las claves nuevas) funciona y da los valores por omisión; `poner_*` validan
(kv entre 0 y 0.5, `n_dovelas` entero entre 5 y 200, nx/ny/pasos enteros >= 1, variante en {"clasica","hvorslev"},
modo válido) y no dejan el proyecto a medias si lanzan; cambiar la norma vacía `sismo["datos"]`.

**T2. `taludes/formato.py` y `taludes/calculo.py`** (`tests/test_calculo.py`, `tests/test_formato.py`). Casos:
- Modelo ACADS 1a de `tests/casos_geometria.py` convertido a `Proyecto` (helper de prueba `proyecto_desde_modelo`),
  norma Personalizada con kh = 0 y mínimos 1.5 / 1.0: Bishop estático dentro de 3 % de `slide2_bishop` (0.987) y
  `verificacion_bishop.estado == "no cumple"`.
- ACADS 1d (kh = 0.15 por Personalizada): `pseudoestatico` Bishop dentro de 3 % de 1.015.
- Modo círculo definido sobre el ejemplo: `analisis` no es None, `busqueda` es None.
- NEC con Z y suelo válidos: `coeficiente.kh` = 0.6·Z·Fa (usa los valores de `normas/` ya verificados).
- Terreno plano (superficie `[[0,5],[30,5]]`): no lanza; `fs_texto` da "> 100 (sin mecanismo de falla)" si el FS
  sale >= 100 y la verificación cumple; si el motor devuelve `None`, "sin resultado".
- Cancelación: un `progreso` que devuelve False a 0.2 da `cancelado=True` sin lanzar.
- `configurar` con proyecto inválido (`problemas()` no vacío) lanza `ValueError` con ese mensaje.
- `fs_texto`: 1.2345 -> "1.234" (o "1.235" por redondeo estándar, documentar), 1e15 -> ">100...", None.

**T3. `Documento.resultado`** (`tests/test_documento.py` ampliado): `resultado` se invalida con editar, deshacer,
rehacer, nuevo y abrir, y los observadores se notifican; `poner_resultado(r)` lo asigna y notifica.

**T4. Hilo de cálculo** (`gui/trabajo.py`): `Trabajo(QObject)` con señales `progreso(float)`, `terminado(object)`,
`fallo(str)`; se mueve a un `QThread`; `cancelar()` pone una bandera que el callback de progreso lee. Prueba de humo:
lanza el cálculo del ejemplo, espera la señal `terminado` (bucle de eventos con límite de 60 s) y comprueba que el
resultado tiene FS; otra prueba cancela a mitad y recibe `cancelado=True`. Un error de `configurar` llega por `fallo`.

**T5. Pestaña Sismo** (`gui/pestana_sismo.py`). Izquierda: grupo "Datos de la norma" con los campos generados desde
`norma.campos()` (norma y condición vienen del proyecto; mostrar su nombre arriba), grupo "Componente vertical" con
`kv`. Derecha: grupo "Coeficiente sísmico" con kh grande (4 decimales) y la tabla de pasos (descripción, fórmula,
valor, cita) y grupo "FS mínimos" con estático y pseudo-estático y sus citas. Todo se recalcula en vivo al editar; un
dato inválido o ausente muestra el motivo en rojo suave en vez de la tabla. Cada cambio va por `documento.editar`.
Pruebas de humo: con NEC se ven los campos de zona y suelo; elegir zona/suelo cambia kh; con CE.020 y Personalizada
aparecen los campos de kh y de FS mínimos; un valor fuera de rango muestra el error y no cambia el proyecto; cambiar de
norma en la pestaña Proyecto reconstruye los campos.

**T6. Pestaña Análisis** (`gui/pestana_analisis.py`). Izquierda, con `estilo.columna_izquierda`: selector de modo
(Búsqueda / Círculo definido); en búsqueda: grilla (x_min, x_max, y_min, y_max, nx, ny), tangencias (y_min, y_max,
pasos) y botón **Proponer** (borra el valor explícito y vuelve a la propuesta automática); en círculo: xc, yc, R;
opciones: n dovelas, variante de Fellenius (Clásica / Hvorslev, con una nota corta de qué es cada una), profundidad
mínima, peso mínimo, refinar. Debajo, botón primario **Calcular**, botón **Cancelar** (solo activo durante el
cálculo), barra de progreso y una línea de estado. Derecha: el dibujo del talud (reutiliza el dibujo de estratos y
superficie de la fase 5, sin herramientas de edición del modelo) con la grilla de centros como rectángulo con puntos,
editable en el dibujo (arrastrar el rectángulo o sus esquinas con ajuste a grilla opcional) y, en modo círculo, el
círculo con su centro arrastrable y un asa en el borde para el radio. Las tangencias se muestran como dos líneas
horizontales finas discontinuas. Los cambios del dibujo y de los campos se sincronizan en los dos sentidos vía
`Documento`. **Calcular** valida con `configurar` (si falla: mensaje, sin hilo), lanza el `Trabajo`, bloquea la
edición mientras corre, y al terminar guarda `documento.poner_resultado` y salta a la pestaña Resultados. Pruebas de
humo: **Proponer** restaura; editar un campo cambia el proyecto; el rectángulo arrastrado en el dibujo actualiza los
campos; Calcular sobre el ejemplo termina y deja `documento.resultado`; Calcular con el proyecto inválido muestra el
mensaje y no abre hilo.

**T7. Pestaña Resultados** (`gui/pestana_resultados.py`). Arriba un selector de **condición** (Estática /
Pseudo-estática) y de **método** (Bishop / Fellenius). Subpestañas:
1. **Resumen:** tabla con una fila por condición y método: FS (`fs_texto`), mínimo, margen en %, estado con colores
   `cumple / no cumple / inestable / sin resultado` (usar `formato.estado_color`), más kh y círculo crítico (centro y
   radio) y un recuadro con los avisos (motor y capa) y, si el crítico quedó en el borde de la grilla, un aviso
   claro con la sugerencia de ampliar la grilla.
2. **Círculo crítico:** el dibujo del talud con el círculo, la masa deslizante sombreada, las dovelas (líneas
   verticales desde la superficie hasta la base en los `bordes`) y la leyenda del FS; botón **Guardar imagen**
   (`Lienzo.exportar_png`, con el diálogo de archivo de `qtk.mensajes`).
3. **Dovelas:** tabla con todo lo de cada dovela: n, b, α, Δl, W, c, φ, u, y los términos del método elegido
   (actuante, sismo, resistente, m_α si es Bishop) y las sumas al pie.
4. **Mapa de FS:** el talud con los centros de la grilla coloreados por FS (escala de verde a rojo con leyenda; el
   mínimo marcado) del método y condición elegidos; en modo círculo la subpestaña no aparece.
Sin resultado: un cartel centrado "Resultados desactualizados: calcule de nuevo en la pestaña Análisis" (o "Aún no
hay resultados"). Pruebas de humo: tras calcular el ejemplo, el resumen tiene 4 filas; cambiar condición y método
actualiza el dibujo y la tabla de dovelas (n filas = n dovelas + total); invalidar el documento muestra el cartel;
el modo círculo oculta el mapa.

**T8. Integración, capturas y cierre.** En `gui/app.py` el orden de pestañas pasa a Proyecto, Geometría, Materiales,
Sismo, Análisis, Resultados. Cerrar la ventana con un cálculo en curso lo cancela limpiamente. `docs/fuentes/
captura_fase6.py` genera `docs/validacion/fase6_sismo.png`, `fase6_analisis.png`, `fase6_resumen.png`,
`fase6_circulo.png`, `fase6_dovelas.png`, `fase6_mapa.png` con el ejemplo ya calculado (NEC con zona y suelo
cualquiera válidos) a 1400 x 850; mira las PNG con Read: sin textos cortados, sin " · ", colores de marca.
Actualizar `CLAUDE.md`: tabla de fases (fase 6 "Lista para revisión del autor, rama `fase6-analisis`", fase 7
"siguiente"), mapa de archivos nuevos, número de pruebas, quitar de "Pendientes conocidos" lo de la fase 6 que
quedó resuelto y declarar `PySide6` en `pyproject.toml` (`dependencies = ["PySide6>=6.6"]`). Suite completa en verde.

## Fuera de alcance
Memoria PDF; exportar a otros formatos; círculos definidos por punto en la interfaz; mapa de círculos con FS menor
que el mínimo (anotar como pendiente si no cabe); ayuda de kh desde Z de la E.030; instalador.
Si el plan choca con la realidad del código, resolver con el criterio más simple y anotarlo como "ruling" (qué y por
qué) en el reporte final.

## Review Focus
El hilo nunca toca widgets; cancelar deja la interfaz usable; el resultado se invalida con cualquier cambio;
conversión de textos a números antes de las normas; ningún valor normativo cambiado; motor intacto
(`git diff main -- taludes/motor` vacío); redondeo y "sin mecanismo de falla" aplicados en todas las vistas;
sincronización dibujo <-> campos sin bucles.
