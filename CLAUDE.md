# CLAUDE.md - Programa de estabilidad de taludes (COTA CERO INGENIERÍA)

Programa de escritorio para Windows que analiza la estabilidad de un talud desde cero, como GEO5 o Slide.
- **Entradas:** geometría dibujada, estratos, nivel freático, cargas y sismo pseudo-estático.
- **Cálculo:** Fellenius y Bishop simplificado, con búsqueda del círculo crítico.
- **Salidas:** verificación normativa (NEC, NSR-10, CE.020, Personalizada) y memoria en PDF.

Se venderá a ingenieros latinoamericanos, más barato que GEO5 o Slide. El nombre comercial está por definir
(provisional: ZeroSlope). Es hermano de ZeroBeam (`..\Beam_Design_py`, ver su CLAUDE.md), del que hereda tecnología,
marca y forma de trabajo.

**Leer solo cuando haga falta** (son largos):

| Documento | Ruta |
|---|---|
| Diseño aprobado (la autoridad) | `docs/superpowers/specs/2026-11-28-programa-taludes-design.md` |
| Fórmulas y normas verificadas, con citas | `docs/bases_de_calculo.md` |
| Planes por fase | `docs/superpowers/plans/` |
| Validaciones | `docs/validacion/` |

## Cómo trabajar con el autor (obligatorio)
- **Responder siempre en español**, breve y claro. El autor es ingeniero civil.
- **Por fases:** se programa una fase, el autor la revisa y la aprueba antes de seguir. No adelantar fases.
- **Unidades MKS:** m, tonf (por metro de profundidad), tonf/m³, tonf/m², grados; γ_w = 1.0 tonf/m³.
- **Marca COTA CERO:**
  - verde **#08FE75** con negro, bordes finos en #05B957 y títulos en negro;
  - logo y la leyenda "© año COTA CERO INGENIERÍA. Todos los derechos reservados.";
  - nunca " · " como separador (usar " - "); el "·" de multiplicación en fórmulas sí se mantiene;
  - nada con aspecto de IA (azul marino, textos genéricos).
- **Una sola área de trabajo, como ETABS y SAP2000** (desde el 14/12/2026): sin pestañas principales y sin menú Editar.
  Las funciones nuevas entran por un menú y, si tienen icono, por la barra; los datos se definen en **ventanas emergentes**
  (menú Definir, con Aceptar y Cancelar) y lo que se ve sobre el dibujo entra como **modo** o en el panel derecho.
  Deshacer y Rehacer son iconos y Ctrl+Z / Ctrl+Y. El verde #08FE75 va solo en la herramienta activa, el modo, Calcular
  y la selección.
- **Ningún valor normativo sin verificarlo en el documento oficial.** La cita se guarda junto al valor.
- Validar todo contra casos publicados y reportar las diferencias en %.
- El motor (`taludes/motor/`) es **Python puro**: no importa Qt ni numpy.

## Flujo para gastar pocos tokens (pedido por el autor)
- **Opus (sesión principal) lidera:**
  - escribe el plan de cada fase (skill superpowers:writing-plans) con firmas, pruebas y valores exactos;
  - revisa los reportes;
  - comunica al autor.
- **Sonnet construye:**
  - **un solo** subagente por fase (`Agent`, `model: "sonnet"`) ejecuta el plan completo con TDD (prueba que falla,
    código, suite completa) y hace un commit por tarea;
  - reporta las desviaciones del plan como "rulings".
- **Opus revisa:**
  - un subagente final (`model: "opus"`) revisa `main..HEAD` con el "Review Focus" del plan;
  - los hallazgos Important los corrige un subagente Sonnet con TDD;
  - los Minor se anotan como pendientes.
- **Haiku lee:** solo para lecturas largas y mecánicas (extraer PDFs, buscar en muchos archivos). Para leer un archivo
  corto, hacerlo directamente.
- **Ahorro en la sesión principal:**
  - no leer archivos enteros sin necesidad: usar Grep u offset/limit;
  - truncar las salidas largas (`| tail`);
  - no repetir en el chat lo que ya está en los documentos.
- **Ramas:**
  - cada fase en una rama `faseN-<tema>`;
  - con la aprobación del autor: `git merge` a `main`, borrar la rama y marcar "Aprobada (fecha)" en la tabla de abajo;
  - sin push: no hay remoto;
  - los commits van en español y **sin** línea `Co-Authored-By` ni mención de Claude (pedido del autor el 26/12/2026; el repositorio es público).

## Ejecutar
```
python main.py                            # abre el programa (una sola área de trabajo: modos Modelo, Análisis y Resultados)
python -m pytest -q                       # 879 pruebas (~5 a 20 min según la máquina)
python docs/fuentes/validacion_fase1.py   # Maple y PUCE con dovelas dadas -> docs/validacion/fase1.md
python docs/fuentes/validacion_fase2.py   # barrido ACADS y Yamagami-Ueta vs Slide2 -> fase2.md (~2 min)
python docs/fuentes/dibujo_fase2.py       # PNG del modelo, el círculo y las dovelas (~2 min)
python docs/fuentes/validacion_fase3.py   # búsqueda frente a Slide2 y rendimiento -> fase3.md (~30 s)
python docs/fuentes/dibujo_fase3.py       # mapas de FS y círculo crítico -> fase3_*.png
python instalador/construir.py            # Setup_ZeroSlope_1.0.0.exe en instalador/salida (PyInstaller + Inno Setup; autoprueba del .exe; ~12 min, --sin-ayuda si los 4 PDF ya están)
python main.py --autoprueba <carpeta>     # prueba sin ventanas (cálculo, ACADS 1(c), archivo, figuras, memoria); reporte en <carpeta>/autoprueba.txt, código de salida 0 si todo OK
python docs/fuentes/validacion_metodos_rigurosos.py  # Janbu, Spencer y M-P frente a Slide2 (ACADS 1a, 1c, 1d) y tiempos -> docs/validacion/metodos_rigurosos.md (~1.5 min)
python docs/fuentes/validacion_fase8.py   # ruta completa (Proyecto -> calculo.ejecutar) frente a Slide2 -> fase8_ruta_completa.md (~20 s)
python docs/fuentes/generar_ayuda.py      # regenera los 3 PDF de taludes/ayuda/ (corre validaciones, suite y memoria; ~2.5 min; --rapido las omite)
python docs/fuentes/captura_interfaz.py   # 3 modos (1400x850 y 1100x680, claro y oscuro) y cada ventana -> docs/validacion/interfaz_*.png (~30 s)
python docs/fuentes/memoria_ejemplo.py    # docs/Memoria_ejemplo.pdf con empresa ficticia, logo, adjunto y textos (--papel A4|Carta; no toca el perfil real)
python docs/fuentes/manual.py             # Manual de inicio rápido -> taludes/ayuda/Manual_inicio_rapido_ZeroSlope.pdf (capturas docs/validacion/manual_*.png; necesita Tectonic)
```
Python 3.14 con pytest, pymupdf y matplotlib. matplotlib solo se usa en `docs/fuentes/`.

## Estado de las fases
| Fase | Contenido | Estado |
|---|---|---|
| 1 | Motor con dovelas dadas: Fellenius (clásica y Hvorslev), Bishop, sismo, momento externo | **Aprobada (30/11/2026)**, diferencia máxima 0.28 % |
| 2 | Geometría y discretización | **Aprobada (30/11/2026)**, diferencia máxima 0.46 % frente a Slide2 |
| 3 | Búsqueda del círculo crítico | **Aprobada (30/11/2026)**, diferencia máxima 0.70 % frente a Slide2, búsqueda completa ~2 s |
| 4 | Normas: NEC, NSR-10, CE.020, Personalizada (`taludes/motor/normas/`) | **Aprobada (30/11/2026)**, unida a `main` (revisada por Opus y corregida) |
| 5 | Interfaz: ventana, Proyecto, Geometría (dibujo + tabla), Materiales | **Aprobada (30/11/2026)**, unida a `main` |
| 6 | Interfaz: Sismo, Análisis, Resultados | **Aprobada (30/11/2026)**, unida a `main` |
| 7 | Memoria PDF (LaTeX + Tectonic, formato de ZeroBeam) | **Aprobada (01/12/2026)**, unida a `main` |
| 8 | PDFs de validación + menú Ayuda + autoprueba | **Aprobada (10/12/2026)**, unida a `main` |
| 9 | Pulido para la venta, tanda 1: tema claro/oscuro, tramas y leyenda, etiquetas sin superponer, Resultados rediseñado, unidades tonf/kN/kgf, PDF sobrios con logo monocromático, manual de inicio rápido | **Aprobada (14/12/2026)**, unida a `main` (plan: `docs/superpowers/plans/2026-12-10-fase9-pulido.md`) |
| - | Interfaz de una sola área de trabajo (menús Definir, Dibujar y Analizar, barra de iconos, explorador, ventanas emergentes, sin pestañas) | **Aprobada (14/12/2026)**, unida a `main` (plan: `docs/superpowers/plans/2026-12-14-interfaz-csi.md`) |
| - | Memoria adaptable por usuario (perfil de empresa, textos propios, adjuntos, Carta y A4, cuatro subpestañas en Memoria) | **Aprobada (14/12/2026)**, unida a `main` (plan: `docs/superpowers/plans/2026-12-11-memoria-adaptable.md`) |
| 10 | Instalador (PyInstaller + Inno Setup, como ZeroBeam): `Setup_ZeroSlope_1.0.0.exe`, versión 1.0.0, licencia MIT | **Aprobada (26/12/2026)**, unida a `main` ( plan: `docs/superpowers/plans/2026-12-26-fase10-instalador.md`) |
| 11 | Cuentas y distribución | Cambiado el 25/12/2026: gratuito y de código abierto (MIT), con cuenta obligatoria en cotacero.xyz para descargar (usuario, correo, país, teléfono; sin verificar). La web con cuentas está unida a su `main` (repositorio `Website`), sin publicar; falta crear el repositorio de GitHub y publicar |
| - | Ajustes de interfaz (explorador que cede alto por modo, iconos y atajos, memoria con una sola sección Observaciones, textos y dibujo) | **Aprobada (21/12/2026)**, unida a `main` |
| - | Janbu corregido, Spencer y Morgenstern-Price (motor GLE, métodos elegibles en Análisis, memoria y validación) | **Aprobada (15/12/2026)**, unida a `main` (plan: `docs/superpowers/plans/2026-12-15-janbu-mp-spencer.md`), diferencia máxima 0.70 % frente a Slide2 |

**Fase 5, puntos de partida.** La interfaz usa PySide6 y **copia y adapta** de ZeroBeam:
- `beam_design/gui/qtk.py` (Lienzo con QPainter, Texto, Arbol, Var);
- `estilo.py` y `marca.py`;
- los recursos de `gui/recursos/`.

La geometría **se dibuja con el mouse y se edita en una tabla de coordenadas**, sincronizadas en los dos sentidos. Las
trampas del entorno Qt están en el CLAUDE.md de ZeroBeam: modo oscuro de Windows, capturas con `WA_DontShowOnScreen` y
`grab()`, y no usar `offscreen`.

## Mapa de la interfaz (`taludes/`, fase 5)
| Archivo | Qt | Contenido |
|---|---|---|
| `version.py` | no | `PRODUCTO` (ZeroSlope, provisional), `VERSION`, `EMPRESA`, `EXTENSION=".talud"` |
| `proyecto.py` | no | `Proyecto` (datos editables, JSON, `a_modelo()`, `problemas()`, operaciones atómicas de edición), `proyecto_ejemplo()`, `proyecto_nuevo()` |
| `documento.py` | no | `Documento`: proyecto + deshacer/rehacer (100 pasos, `fusionar` para arrastres, `cortar_fusion`) + observadores + ruta |
| `gui/vista.py`, `gui/herramientas.py` | no | transformación mundo/pantalla; selección, estratos recortados y `Trazado` (se prueban sin Qt) |
| `gui/app.py` | sí | `App`: menús, barra de iconos, barra de dibujo, conmutador de modo, `poner_modo("modelo"\|"analisis"\|"resultados")`, `definir(ventana, dato)`, `acciones[clave]`, bloqueo durante el cálculo; `crear_aplicacion()`, `main()`. En pruebas se sustituyen `_mostrar_datos`, `_mostrar_dialogo` y `_abrir_archivo` |
| `gui/explorador.py` | sí | árbol del proyecto y resultados (clic selecciona, doble clic abre la ventana o el modo) |
| `gui/panel_modelo.py` | sí | panel del modo Modelo: línea activa y tabla de coordenadas, sincronizada con el lienzo |
| `gui/dialogos/base.py` | sí | `DialogoDefinir`: Aceptar y Cancelar, transacción (`documento.iniciar_grupo`), mensaje de error, tamaño recordado en la sesión |
| `gui/dialogos/materiales.py`, `estratos.py`, `sismo.py`, `cargas.py`, `modelo.py`, `memoria.py` | sí | ventanas del menú Definir y de Memoria (esta sin transacción, botón Cerrar); `gui/dialogo_proyecto.py` usa la misma base |
| `gui/lienzo_talud.py` | sí | `LienzoModelo` (dibujo, zoom, desplazamiento, menú del clic derecho) y `LienzoTalud` (edición con el mouse) |
| `gui/controles_estado.py` | sí | barra de estado: coordenadas del cursor y ajuste a la grilla |
| `gui/iconos.py`, `gui/recursos/iconos/` | sí | iconos SVG de línea (24x24, trazo 1.6, `currentColor`) pintados con el color del tema |
| `gui/qtk.py`, `estilo.py`, `marca.py`, `tablas.py` | sí | piezas copiadas de ZeroBeam y ayudas de tablas; `tablas.EncabezadoHtml` pinta subíndices (`γ<sub>nat</sub>`) en los encabezados; `estilo.etiqueta` y `estilo.subindices` para etiquetas con subíndices; `qtk.mensajes` fija los botones en español |

Toda edición pasa por `documento.editar(descripcion, fn, fusionar=False)`: si `fn` lanza, el proyecto se restaura.
Las ventanas de definición agrupan sus cambios con `iniciar_grupo`, `aceptar_grupo` (un solo paso de deshacer, ninguno
si no hubo cambios) y `cancelar_grupo`; no se anidan grupos. Los widgets se refrescan con un indicador `_refrescando`
para no entrar en bucle.

## Mapa de la interfaz, fase 6 (`taludes/`)
| Archivo | Qt | Contenido |
|---|---|---|
| `calculo.py` | no | `configurar(proyecto)` valida y arma la `Configuracion`; `ejecutar(proyecto, progreso)` hace la pasada estática (kh = 0) y la pseudo-estática y devuelve `ResultadoCalculo` (`estatico` y `pseudoestatico` son `ResultadoCondicion`, con `verificacion_bishop` y `verificacion_fellenius`); `grilla_efectiva()`; `datos_de_norma()` convierte los textos a número |
| `formato.py` | no | `fs_texto` (3 decimales; >= 100 es "> 100 (sin mecanismo de falla)"; None es "sin resultado"), `num`, `kh_texto`, `margen_texto`, `estado_color`, `a_numero` |
| `proyecto.py` | no | datos nuevos `sismo` ({"datos", "kv"}) y `analisis` (modo, círculo, grilla, tangencias, dovelas, variante, filtros, refinar); `poner_sismo_dato`, `poner_kv`, `poner_analisis`, `poner_norma` y `poner_pais` (cambiar la norma vacía `sismo["datos"]`) |
| `documento.py` | no | `resultado` (no se guarda; se invalida con editar, deshacer, rehacer, nuevo y abrir), `poner_resultado()` y `resultado_desactualizado` |
| `gui/trabajo.py` | sí | `Trabajo`: cálculo en un `QThread` con señales `progreso`, `terminado`, `fallo` y `cancelar()`; el hilo trabaja con una copia del proyecto y nunca toca widgets |
| `gui/panel_sismo.py` | sí | contenido de la ventana Norma y sismo: campos desde `norma.campos()`, kv, kh con la tabla de pasos y citas, y FS mínimos |
| `gui/panel_analisis.py`, `lienzo_analisis.py` | sí | panel del modo Análisis (modo, grilla, tangencias, círculo definido, opciones, Calcular, Cancelar y avance) y su dibujo, con la grilla y el círculo arrastrables |
| `gui/panel_resultados.py`, `lienzo_resultados.py` | sí | panel del modo Resultados (condición, método, círculo o mapa, veredicto, tarjetas, avisos) y ventanas no modales Resumen y Tabla de dovelas |

Mientras corre un cálculo quedan bloqueados los menús de edición, los iconos, los atajos, el explorador, los otros modos y
las ventanas de resultados. Un cálculo cancelado no guarda resultados. Cerrar la ventana lo cancela. Sin resultado, el
modo Resultados está deshabilitado; si el proyecto cambió, avisa "Resultados desactualizados". Los lienzos de Análisis y
Resultados no se dibujan mientras están ocultos (`LienzoPerezoso`).

## Mapa de la memoria, fase 7 (`taludes/`)
| Archivo | Qt | Contenido |
|---|---|---|
| `rutas.py` | no | `empaquetado()`, `datos_usuario()` (`%LOCALAPPDATA%\ZeroSlope`) |
| `memoria.py` | no | `documento(proyecto, resultado, figs, opciones)` arma el `.tex` (puro, no recalcula); `generar(proyecto, resultado, ruta_pdf, figs, opciones, compilar)` escribe `<nombre>_archivos/` y compila con Tectonic; `OpcionesMemoria(nivel, incluir_mapa, incluir_dovelas)`; `veredicto()` (CUMPLE solo si los 2 métodos cumplen en las 2 condiciones); `tx()` escapa y `sub()` pone subíndices; `compilar_tex()` lanza `RuntimeError` con el final del registro |
| `gui/figuras.py` | sí | `generar_figuras(proyecto, resultado, carpeta, opciones)`: PNG con los lienzos de la interfaz (1100 x 600, escala 2, sin marca de agua): `modelo`, `critico_<cond>_<metodo>` y `mapa_<cond>_<metodo>` |
| `gui/panel_memoria.py` | sí | contenido de la ventana Memoria: datos del documento (`proyecto.datos`: código, número, revisión, plano, título, registro, revisor), nivel y casillas, **Generar memoria** (figuras en el hilo de la interfaz, compilación en un `QThread`) |

`proyecto.poner_dato(clave, valor)` edita los textos del proyecto. Editar solo `datos` ya no invalida el resultado.
`tests/casos_memoria.py` da proyectos y resultados de ejemplo (un solo cálculo por sesión).

## Mapa de la fase 8 (validación, ayuda y autoprueba)
| Archivo | Qt | Contenido |
|---|---|---|
| `taludes/ayuda.py` | no | `carpeta()` (`taludes/ayuda/`; empaquetado: `sys._MEIPASS/ayuda` o junto al .exe, el empaquetado real es de la fase 9), `documentos()` (los PDF que existen), `DOCUMENTOS` |
| `taludes/ayuda/` | - | `Validacion_ZeroSlope.pdf`, `Revision_normativa_ZeroSlope.pdf`, `Memoria_ejemplo.pdf` (se regeneran con `generar_ayuda.py`; de las carpetas `_archivos` solo se versiona el `.tex`) |
| `gui/app.py` | sí | menú Ayuda: las 4 acciones (el Manual de inicio rápido primero) (`acciones_ayuda`, `abrir_ayuda(nombre)`, `_abrir_archivo` sustituible en pruebas) antes de "Acerca de" |
| `taludes/autoprueba.py` | casi no | `ejecutar(carpeta, extra)` devuelve `ResultadoPaso(nombre, ok, detalle, segundos)`; pasos aislados; `proyecto_acads_1c()` repite los datos de `tests/casos_geometria.py` (una prueba los compara) |
| `main.py` | - | `--autoprueba [carpeta]` y registro de errores de arranque en `%LOCALAPPDATA%\ZeroSlope\error.txt` |
| `Proyecto.desde_modelo(modelo, **campos)` | no | convierte un `Modelo` del motor en `Proyecto` (el helper de las pruebas delega en él) |
| `docs/fuentes/latex_doc.py` | no | `DocumentoLatex` (portada, índice, preámbulo de la memoria, `compilar`), `markdown()` (subconjunto a LaTeX), `Crudo` (texto ya en LaTeX); `" · "` como separador pasa a `" - "` y como multiplicación se conserva |
| `docs/fuentes/revision_normativa.py` | no | contenido del PDF de normas, generado desde `NORMAS[...]`; de `bases_de_calculo.md` solo lee fechas y URL |
| `docs/fuentes/generar_ayuda.py`, `validacion_fase8.py` | no | ver "Ejecutar" |

## Mapa de la memoria adaptable (`taludes/`)
La memoria del usuario no lleva nada de COTA CERO ni verde (marca solo en la interfaz); es de la empresa del usuario,
con una línea discreta "Calculado con ZeroSlope" en el pie (desactivable). Los PDF propios (validación, revisión
normativa, manual) usan un perfil explícito de COTA CERO (`PERFIL_COTA_CERO` en `docs/fuentes/latex_doc.py`).
| Archivo | Qt | Contenido |
|---|---|---|
| `perfil.py` | no | `PerfilEmpresa` (datos, `color_acento`, `pie` con {empresa} {proyecto} {fecha} {anio}, `mostrar_zeroslope`, `papel`), `PALETA_ACENTO`, `cargar`, `guardar`, `ruta_logo`, `importar_logo` (PNG con alfa, <= 2000 px, SVG por convertidor inyectado), `quitar_logo`, `validar_color` (contraste >= 4.5 con blanco), `pie_formateado`. Carpeta: `%LOCALAPPDATA%\ZeroSlope\perfil`; toda función acepta `carpeta` |
| anexo de dovelas | - | va en páginas horizontales de verdad con el entorno `apaisado` del preámbulo (cambia `\pdfpagewidth/height` y usa `\newgeometry{layoutwidth, layoutheight}`; no se usa `pdflscape`, que gira encabezado y pie) |
| `proyecto.py` | no | `Proyecto.memoria` = {alcance, observaciones, revisiones (<= 12), logo_cliente, adjuntos}; operaciones atómicas (`poner_memoria_texto`, `poner_revisiones`, `poner_logo_cliente`, `agregar_adjunto`, `poner_titulo_adjunto`, `mover_adjunto`, `borrar_adjunto`); imágenes validadas con Pillow, <= 1600 px y <= 8 MB en total; editar `memoria` no invalida el resultado |
| `memoria.py` | no | `OpcionesMemoria` (+ `papel`, `incluir_listas`, `incluir_limitaciones`, `incluir_adjuntos`), `Logos`, `parrafos()` (texto libre escapado), `alcance_base()`, `sec_limitaciones()`, `anexo_dovelas()`, `anexo_adjuntos()`, `escribir_imagenes()`; `documento(..., perfil, logos)` y `generar(..., perfil=None, carpeta_perfil=None)` (None = perfil del disco; las pruebas y los scripts inyectan ambos) |
| `gui/subpestanas_memoria.py` | sí | `SubEmpresa` (perfil, se guarda al instante, no modifica el proyecto), `SubDocumento` (datos, logo del cliente, revisiones), `SubTextos` (alcance, observaciones, adjuntos), `SubContenido` (nivel, secciones, papel) |
| `gui/panel_memoria.py` | sí | `PanelMemoria(documento, mensaje, carpeta_perfil=None)`: las 4 subpestañas y **Generar memoria** |
| `gui/qtk.py`, `gui/figuras.py` | sí | `Lienzo.escala_texto` (1.0 en pantalla, `figuras.ESCALA_TEXTO` = 1.7 en las figuras) y `reservar_leyenda` en los lienzos de resultados |
Las pruebas redirigen `perfil.carpeta_defecto` a una carpeta temporal (`tests/conftest.py`); los scripts de captura y de ejemplo usan un perfil ficticio temporal.

## Mapa de la fase 9 (pulido)
| Archivo | Qt | Contenido |
|---|---|---|
| `taludes/configuracion.py` | no | `cargar()`, `guardar()`, `actualizar(**)`: tema y unidades en `%LOCALAPPDATA%\ZeroSlope\configuracion.json` |
| `taludes/unidades.py` | no | sistemas "tonf" (interno), "kN" y "kgf": `convertir(valor, magnitud, sistema, sentido)`, `etiqueta`, `decimales`. Solo presentación: el cálculo y el archivo `.talud` siempre en tonf y m (`Proyecto.unidades` guarda el sistema elegido; cambiarlo no invalida el resultado) |
| `taludes/avisos.py` | no | `avisos_mostrados`, `ampliar`, `ampliacion`: avisos del Resumen sin duplicados y la ampliación de la grilla |
| `gui/tema.py` | sí | `Tema` (`CLARO`, `OSCURO`), `poner`, `actual`, `suscribir` (referencias débiles: solo métodos enlazados); los lienzos leen `self.tema`; las figuras y "Guardar imagen" fuerzan `CLARO` (`tema_fijo`) |
| `gui/tramas.py`, `gui/etiquetas.py` | sí | tramas de materiales (arena, arcilla, limo, grava, relleno, roca, turba) y colocador de etiquetas sin superposición |
| `gui/estilo.py` | sí | `hoja_estilo(tema)`, `aplicar_tema`, `poner_caja` (propiedades QSS dinámicas, sin estilos en línea) |
| `gui/app.py` | sí | menú Ver > Tema y botón de unidades (`estado_unidades`) en la barra de estado |
| `docs/fuentes/app_captura.py`, `captura_interfaz.py`, `manual.py` | no | ventana de captura sin tocar la configuración; capturas de la interfaz; manual de inicio rápido |

Los PDF (memoria, validación, revisión normativa, manual) son sobrios: gris, negro y blanco, logo `zeroslope_mono_negro.png`,
sin verde; `\cumple` (recuadro negro con texto blanco), `\nocumple` e `\inestable` (recuadro de borde grueso) se distinguen
también en blanco y negro; el único color es un rojo apagado (#8B2E2E) en "NO CUMPLE" y el banner de la portada.

## Mapa del instalador (`instalador/`, fase 10)
- `zeroslope.spec` (PyInstaller, carpeta `ZeroSlope`; datos: recursos, `tectonic_cache` y `tectonic.exe` en `taludes/bin`), `zeroslope.iss` (Inno Setup, `{autopf}\ZeroSlope`, admin, se borra `%LOCALAPPDATA%\ZeroSlope` al desinstalar).
- `construir.py`: imágenes, PDF de ayuda, PyInstaller, copia de los 4 PDF a `dist/ZeroSlope/ayuda`, `LICENCIA.txt`, `terceros.py` (carpeta `licencias`), autoprueba del .exe con `LOCALAPPDATA` temporal y Inno Setup. `taludes/ayuda.carpeta()` busca `ayuda` junto al .exe.
- `imagenes.py` (BMP del asistente), `licencia.txt` (MIT), `LEEME_INSTALACION.txt`, `version_info.txt`, `licencias_base/` (LGPL y GPL de Qt).
- `tectonic_cache/` (copiada de ZeroBeam, 43 MB, suficiente para la memoria sin internet), `dist/`, `build/` y `salida/` no se versionan.
- Resultado: programa ~243 MB, Setup ~63 MB. Sin firma digital.

## Mapa del motor (`taludes/motor/`)
| Archivo | Contenido |
|---|---|
| `modelo.py` | `Dovela(b, alfa, W, c, phi, u, d, Q, dl)`; `Material`, `CargaPuntual`, `CargaDistribuida`, `Circulo` y `Modelo` (superficie, materiales, y_fondo, contactos, nivel_freatico, cargas, gamma_w) |
| `geometria.py` | `Polilinea` (x creciente, `y_en`), `cruces()`, `cortes_circulo()` |
| `gle.py` | `janbu(...)` (Janbu simplificado por equilibrio de fuerzas con `f0` de Janbu, b1 0.69 / 0.31 / 0.50), `spencer(...)` y `morgenstern_price(...)` (formulación GLE: N, E, X por dovela en forma cerrada, `Fm` y `Ff`, λ con `Fm = Ff`; Spencer con f = 1 y M-P con semiseno; Newton conjunto en (F, λ) con respaldo robusto por secante y barrido; sin convergencia devuelve `fs=None` y el aviso `sin_convergencia`). Devuelven `ResultadoFS` con `lam`, `f0`, `fs_sin_corregir` y filas con `normal`, `E`, `X` |
| `metodos.py` | `fellenius(dovelas, R, variante="clasica"\|"hvorslev", kh, kv, M_externo)` y `bishop(...)`, que devuelven `ResultadoFS` (fs, sumas, filas, avisos `Aviso(codigo, mensaje, dovela)`) |
| `dovelas.py` | `discretizar(modelo, circulo, n=30)` devuelve `Discretizacion` (valida, motivo, dovelas, x_entrada, x_salida, sentido, bordes, avisos) |
| `analisis.py` | registro `METODOS` (bishop, fellenius, janbu, spencer, mp), `NOMBRES_METODOS`, `NOMBRES_CORTOS`, `RIGUROSOS`, `validar_metodos`; `analizar_circulo(modelo, circulo, n, kh, kv, variante, metodos=("fellenius","bishop"))` devuelve `AnalisisCirculo` (un campo por método, `.resultado(metodo)`, None si no se calculó) |
| `busqueda.py` | `buscar(modelo, GrillaCentros, Tangencias, OpcionesBusqueda, progreso)` devuelve `ResultadoBusqueda` (`OpcionesBusqueda.metodos`; `.critico(m)` y un mapa `FsCentro.valor(m)` por método, descartados, avisos, cancelada); `grilla_propuesta(modelo)`; `circulo_por_punto()` |
| `normas/` | `NORMAS["NEC"\|"NSR-10"\|"CE.020"\|"Personalizada"]`, con `.campos()`, `.coeficiente_sismico(datos, condicion)` (kh + `Paso` con `Cita`) y `.fs_minimos(condicion, datos=None)`. `verificar(fs, minimo)` devuelve `Verificacion` (cumple, margen, estado: cumple / no cumple / inestable / sin resultado) |

Casos de prueba: `tests/casos.py` (Maple, PUCE A/B/C) y `tests/casos_geometria.py` (ACADS 1a/1c/1d y
Yamagami-Ueta, con los valores de Slide2).

## Métodos elegibles
- El proyecto guarda `analisis["metodos"]` (nuevo: `["bishop", "mp"]`; un `.talud` antiguo sin la clave abre con Fellenius
  y Bishop). Cálculo, veredicto, resultados, figuras y memoria usan solo los elegidos (`ResultadoCondicion.metodos`,
  `.nombres_metodos`, `.critico(m)`, `.verificacion(m)`); el motor sin opciones sigue calculando Fellenius y Bishop con
  los mismos números de antes.
- Interfaz: grupo "Métodos" en el modo Análisis (no deja quitar el último); la tabla de dovelas suma N (Janbu) y N, E, X
  (Spencer y M-P). Memoria: teoría, tablas, limitaciones, notación y referencias solo de los métodos calculados.
- Validación: `docs/validacion/metodos_rigurosos.md` (ACADS 1(a), 1(c), 1(d) frente a Slide2, máx. 0.70 %; búsqueda
  Bishop + M-P ~5 s por condición, los cinco ~8 a 12 s). Fórmulas y citas en `docs/bases_de_calculo.md`, sección 4b.

## Decisiones tomadas (no reabrir sin que el autor lo pida)
- **Contactos entre estratos como en GEO5:** polilíneas de borde a borde, recortadas a la superficie; pueden
  coincidir, pero no cruzarse.
- **Janbu, Spencer y M-P:** Janbu ignora el momento externo (no plantea momentos); f = 0 en la última dovela (X_n = 0);
  una solución con avisos (tracción entre dovelas, normal efectiva negativa, m_alfa bajo) no se acepta del Newton
  rápido y se rehace con el método robusto; sin convergencia no se informa FS.
- **Fellenius:** la variante predeterminada es la clásica `u·Δl`; la del informe de la PUCE (`u·Δl·cos²α`) se llama
  "hvorslev".
- **Bishop:**
  - punto fijo desde el FS de Fellenius y, si falla o entra en un ciclo, la menor raíz válida por barrido y bisección;
  - aviso si m_α < 0.2;
  - usa `b = Δl·cos α`.
- **Cargas:**
  - de servicio, con `factor` = 1.0 por defecto;
  - `Q` no recibe fuerza sísmica;
  - la carga puntual se reparte entre las dos dovelas vecinas, de modo que su momento sea exacto.
- **Nivel freático sobre el terreno:** se recorta a la superficie y se avisa (`agua_sobre_terreno`).
- **Base de las dovelas:** la cuerda del arco; las áreas son exactas por tramos lineales.
- **Búsqueda:**
  - los radios se definen por **niveles de tangencia**;
  - el crítico se reporta por separado para cada método;
  - el refinamiento es de 5×5×5;
  - aviso `critico_en_borde` si el crítico queda en el borde de la grilla.
- **NEC:**
  - kh = 0.6·Z·Fa;
  - temporal: kh al 50 % y FS 1.30 / 1.00. Se usa 1.30 de la Tabla 5, más exigente que el 1.25 de la Tabla 4.
- **NSR-10:**
  - a_max = Aa·Fa·I (espectro en T = 0);
  - K_ST = relación·a_max, con la relación de la Tabla H.5.2-1;
  - temporal = columna "construcción", con el sismo al 50 %.
- **CE.020:** kh lo ingresa el profesional (la norma no da fórmula).
- **Personalizada:** el usuario define kh y los FS mínimos, sin valores por defecto.

## Pendientes conocidos
- **Interfaz (menores):**
  - mapa de círculos con FS menor que el mínimo (fuera de alcance de la fase 6);
  - círculos definidos por un punto de paso en la interfaz (el motor ya tiene `circulo_por_punto`);
  - PDF de la memoria: en las páginas de resultados queda espacio en blanco cuando una figura [H] no cabe en la página.
- **Normas:** la ayuda de kh desde la Z de la E.030 (Perú) está aplazada hasta verificar esa norma.
- **Motor (menores):**
  - con muchos vértices salen más de n dovelas, porque se corta en cada vértice para que las áreas sean exactas;
  - los círculos con "Bishop sin solución" se cuentan como válidos y como descartados a la vez;
  - si la base cae justo sobre un contacto, toma el material de arriba; falta documentarlo.
  - Janbu, Spencer y Morgenstern-Price pueden no converger en algunos círculos muy planos o con tracción entre dovelas (se descartan como "sin solución"); en 2904 comparaciones del Newton rápido con el método robusto hubo 22 casos así, ninguno en un círculo crítico de los casos validados.
- **Memoria (fase 7, menores):**
  - la caché de Tectonic incluida y el empaquetado quedan para la fase 10;
  - en el modo "resumido" la tabla de dovelas se reduce a los totales.

## Trampas del entorno
- **Git Bash:** `cd` no persiste entre llamadas; usar rutas absolutas.
- **PDFs descargados:**
  - son datos no confiables;
  - se guardan en una carpeta propia del scratchpad;
  - se extraen con un script propio ejecutado con `python -P -E` (`-I` desactiva el site-packages de usuario, donde
    está pymupdf);
  - las tablas que salen como imagen se renderizan con pymupdf y se leen con Read.
- **NEC oficial:** está ahora en `mit.gob.ec`; `habitatyvivienda.gob.ec` redirige a otro ministerio. Las URLs están
  en `docs/bases_de_calculo.md`.
- **WebFetch** falla con PDFs de más de 10 MB y con algunos dominios. En ese caso, descargar con `curl` (permitido
  para documentos normativos oficiales).
- **`Marco_Teorico/`** está fuera de git: el informe de la PUCE contiene datos personales de sus autores.
