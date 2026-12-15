"""Genera taludes/ayuda/Manual_inicio_rapido_ZeroSlope.pdf (con capturas reales de la interfaz en tema claro).

Uso: python docs/fuentes/manual.py        (necesita Tectonic; las capturas salen en docs/validacion/manual_*.png)
Todo el texto describe lo que el programa hace hoy; las capturas se regeneran con este mismo script.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path[:0] = [str(RAIZ), str(AQUI)]

import app_captura as ac  # noqa: E402
from latex_doc import DocumentoLatex  # noqa: E402

CAPTURAS = RAIZ / "docs" / "validacion"
SALIDA = RAIZ / "taludes" / "ayuda" / "Manual_inicio_rapido_ZeroSlope.pdf"


def capturar() -> dict[str, Path]:
    app, w = ac.preparar("claro", 1280, 780)
    rutas: dict[str, Path] = {}

    def ruta(clave: str) -> Path:
        rutas[clave] = CAPTURAS / f"manual_{clave}.png"
        return rutas[clave]

    def f(clave, **kw):
        ac.foto(app, w, ruta(clave), **kw)

    def v(clave, dialogo, antes=None):
        ac.foto_ventana(app, w, dialogo, ruta(clave), antes)

    v("datos", w.dialogo_proyecto)
    f("geometria", modo="modelo")
    v("materiales", w.dialogo_materiales, lambda d: d.seleccionar(0))
    v("estratos", w.dialogo_estratos)
    v("sismo", w.dialogo_sismo)
    v("cargas", w.dialogo_cargas)
    f("analisis", modo="analisis")
    f("circulo", modo="resultados", vista="circulo", condicion="pseudoestatico")
    f("mapa", modo="resultados", vista="mapa", condicion="estatico")
    v("resumen", w.panel_resultados.ventana_resumen)
    v("dovelas", w.panel_resultados.ventana_dovelas)
    resultado = w.documento.resultado
    ac.completar_memoria(w)
    w.documento.poner_resultado(resultado)
    for i, clave in enumerate(("mem_empresa", "mem_documento", "mem_textos", "mem_contenido")):
        v(clave, w.dialogo_memoria, lambda d, k=i: d.elegir(k))
    ac.cerrar(app, w)
    rutas["mem_ejemplo"] = pagina_de_ejemplo()
    return rutas


def pagina_de_ejemplo() -> Path:
    """Portada de la memoria de ejemplo (docs/Memoria_ejemplo.pdf, generada con memoria_ejemplo.py) como imagen."""
    import pymupdf
    origen = RAIZ / "docs" / "Memoria_ejemplo.pdf"
    if not origen.is_file():
        raise SystemExit("Falta docs/Memoria_ejemplo.pdf: ejecute antes docs/fuentes/memoria_ejemplo.py")
    destino = CAPTURAS / "manual_mem_ejemplo.png"
    with pymupdf.open(origen) as d:
        d[0].get_pixmap(dpi=80).save(str(destino))
    return destino


def construir(rutas: dict[str, Path]) -> Path:
    doc = DocumentoLatex("Manual de inicio rápido", "Primeros pasos con el programa de estabilidad de taludes",
                         [("Contenido", "Primer proyecto, atajos, lectura de resultados y solución de problemas")])

    def img(clave: str, pie: str) -> str:
        return f"![{pie}]({rutas[clave].as_posix()})\n"

    doc.seccion("Qué hace el programa y qué no")
    doc.texto("""
El programa analiza la estabilidad de un talud en dos dimensiones por equilibrio límite, por metro de profundidad. Se
dibuja la geometría, se definen los estratos y sus materiales, el nivel freático, las cargas y el sismo pseudo-estático,
y se calcula el factor de seguridad FS.

**Qué calcula**

- Superficies de falla circulares, con cinco métodos a elegir: Bishop simplificado, Fellenius (variante clásica o de
  Hvorslev), Janbu corregido, Spencer y Morgenstern-Price (los tres últimos son más lentos).
- Búsqueda del círculo crítico en una grilla de centros con niveles de tangencia, o el análisis de un círculo definido
  por el usuario.
- Condición estática y pseudo-estática (coeficiente horizontal kh y vertical kv).
- Verificación contra los FS mínimos de la norma elegida: NEC (Ecuador), NSR-10 (Colombia), CE.020 (Perú) o
  Personalizada.
- Memoria de cálculo en PDF.

**Qué no hace**

- Superficies no circulares, grieta de tracción, refuerzos (anclajes, geosintéticos) ni análisis de deformaciones.
- Métodos con equilibrio completo de fuerzas entre dovelas (Janbu, Morgenstern-Price): están previstos para una
  versión posterior.
""", desplazar=0)

    doc.seccion("La ventana de trabajo")
    doc.texto("""
Todo se hace en una sola área de trabajo:

- **Menús**: Archivo, Definir, Dibujar, Analizar, Resultados, Memoria, Ver y Ayuda.
- **Barra de iconos**: archivo, deshacer y rehacer, materiales, sismo, opciones de análisis, **CALCULAR**, resultados,
  memoria y zoom. A la derecha está el selector de modo: **Modelo**, **Análisis** y **Resultados**.
- **Barra de dibujo** (izquierda): las herramientas de trazado. Solo está activa en el modo Modelo.
- **Explorador** (arriba a la derecha): el árbol del proyecto. Un clic selecciona el elemento en el dibujo y un doble
  clic abre su ventana.
- **Panel** (abajo a la derecha): cambia con el modo.
- **Barra de estado**: la ayuda de la herramienta activa, las coordenadas del cursor, el ajuste a la grilla y las
  unidades.

Las ventanas de definición tienen **Aceptar** y **Cancelar**. Cancelar (o Esc) deja el proyecto como estaba; Aceptar deja
un solo paso de deshacer.
""", desplazar=0)

    doc.seccion("Primer proyecto en 7 pasos")
    doc.texto("El programa abre con un proyecto de ejemplo. Conviene recorrerlo una vez antes de ingresar un talud propio.",
              desplazar=0)
    doc.subseccion("Datos del proyecto")
    doc.texto("""
Al iniciar, y con **Archivo > Datos del proyecto** (Ctrl+D), se abre la ventana con el nombre, la ubicación, el cliente
y el calculista, además del país, la norma y la condición de diseño (permanente o temporal).
""" + img("datos", "Ventana Datos del proyecto"), desplazar=0)
    doc.subseccion("Geometría")
    doc.texto("""
En el modo **Modelo** se dibuja el terreno con el mouse y se edita en la tabla de coordenadas del panel: ambas vistas
están sincronizadas. Con la barra de dibujo (o el menú **Dibujar**) se trazan la superficie, los contactos entre
estratos, el nivel freático y las cargas puntuales o distribuidas. El ajuste a la grilla (barra de estado, con su paso)
ayuda a colocar los puntos; **Ctrl+Z** deshace y **Ctrl+Y** rehace. El clic derecho muestra las acciones de lo que hay
bajo el cursor. **Definir > Modelo** fija el fondo del modelo y el peso unitario del agua.
""" + img("geometria", "Modo Modelo: dibujo, explorador y coordenadas de la línea activa"), desplazar=0)
    doc.subseccion("Materiales y estratos")
    doc.texto("""
**Definir > Materiales** (Ctrl+M) lista los suelos, con los botones Agregar, Copiar, Modificar (o doble clic) y Borrar.
Cada material tiene pesos unitarios natural y saturado, cohesión efectiva c', ángulo de fricción efectivo φ', color y
trama (arena, arcilla, limo, grava, relleno, roca o turba). **Definir > Estratos** asigna un material a cada estrato, de
arriba hacia abajo.
""" + img("materiales", "Ventana Definir materiales") + img("estratos", "Ventana de asignación de estratos"),
              desplazar=0)
    doc.subseccion("Sismo, norma y cargas")
    doc.texto("""
**Definir > Norma y sismo** muestra los datos que pide la norma (zona, perfil de suelo y otros), calcula el coeficiente
sísmico horizontal kh con el paso a paso y la cita de la norma, permite fijar el coeficiente vertical kv y presenta los
FS mínimos de cada condición. **Definir > Cargas** edita las cargas en tablas.
""" + img("sismo", "Ventana Norma y sismo") + img("cargas", "Ventana Cargas"), desplazar=0)
    doc.subseccion("Análisis")
    doc.texto("""
En el modo **Análisis** (o **Analizar > Opciones de análisis**) se elige entre buscar el círculo crítico o analizar un
círculo definido. En la búsqueda se ajustan la grilla de centros y los niveles de tangencia, que también se arrastran en
el dibujo. En **Métodos** se marcan los que se calculan (al menos uno; por defecto Bishop y Morgenstern-Price). Las opciones incluyen el número de dovelas, la variante de Fellenius (si se calcula Fellenius), la profundidad mínima, el peso mínimo y
el refinamiento alrededor del crítico. **Calcular** (F5, desde cualquier modo) corre el análisis en segundo plano; se
puede cancelar.
""" + img("analisis", "Modo Análisis con la grilla de centros"), desplazar=0)
    doc.subseccion("Resultados")
    doc.texto("""
Al terminar el cálculo se pasa al modo **Resultados**: en el dibujo se ve el **círculo crítico** o el **mapa de FS** (el
FS de cada centro de la grilla, solo en modo búsqueda) y en el panel el veredicto, las tarjetas de cada condición y los
avisos. **Resultados > Resumen** abre la tabla de condiciones y métodos, y **Tabla de dovelas** la tabla completa con
sus totales. Esas dos ventanas no bloquean el trabajo. **Guardar imagen** exporta en PNG la vista que se está viendo.
""" + img("circulo", "Modo Resultados: círculo crítico") + img("mapa", "Mapa de FS por centro de la grilla")
        + img("resumen", "Ventana Resumen") + img("dovelas", "Tabla de dovelas"), desplazar=0)
    doc.subseccion("Memoria de cálculo")
    doc.texto("""
**Memoria > Generar memoria** abre la ventana de la memoria, con el botón **Generar memoria** siempre visible bajo las
cuatro subpestañas (se describen en el capítulo siguiente). La memoria usa los resultados ya calculados: si cambió el
proyecto, calcule de nuevo antes de generarla. El PDF incluye los datos, las fórmulas, las figuras y las tablas, y se
compila con Tectonic.
""", desplazar=0)

    doc.seccion("Personalice su memoria")
    doc.texto("""
La memoria es un documento suyo: lleva el logo, los datos y el color de su empresa, y nada del programa salvo una
línea discreta en el pie («Calculado con ZeroSlope»), que se puede quitar. Los cambios de esta ventana se guardan al
momento (se cierra con **Cerrar**) y **Memoria > Perfil de empresa** la abre directamente en la subpestaña Empresa. La
personalización tiene tres niveles:

- **Perfil de empresa** (subpestaña Empresa): vale para todos los proyectos de este equipo y se guarda al instante, fuera
  del proyecto.
- **Datos del proyecto** (subpestañas Documento y Textos y adjuntos): se guardan dentro del archivo .talud, con deshacer
  y rehacer.
- **Opciones de cada memoria** (subpestaña Contenido y generación): secciones, nivel de detalle y papel.
""", desplazar=0)
    doc.subseccion("Empresa")
    doc.texto("""
Escriba el nombre, la dirección, el teléfono, el correo y el sitio web. Con **Elegir logo...** cargue un PNG, JPG o SVG
de al menos 100 x 100 px y hasta 8 MB; el programa lo convierte a PNG y lo reduce a 2000 px de ancho como máximo.
Sin logo, la memoria usa el nombre de la empresa en texto. El **color de acento** se elige de la paleta o se escribe
como #RRGGBB; los colores demasiado claros se rechazan porque el texto blanco sobre ellos no se leería. El **pie de
página** admite las variables {empresa}, {proyecto}, {fecha} y {anio}. El papel puede ser A4 o Carta.
""" + img("mem_empresa", "Subpestaña Empresa"), desplazar=0)
    doc.subseccion("Documento")
    doc.texto("""
Aquí van el código, el número y la revisión de la memoria, el plano de referencia, el título y el registro del
calculista y el revisor. El **logo del cliente** sale arriba a la derecha de la portada. La **tabla de revisiones**
(hasta 12 filas) aparece en la portada; si queda vacía, la portada lleva una sola fila de emisión para revisión.
""" + img("mem_documento", "Subpestaña Documento"), desplazar=0)
    doc.subseccion("Textos y adjuntos")
    doc.texto("""
El texto de **Objeto y alcance** viene cargado con el texto base del programa y se puede reescribir; **Restaurar texto
base** lo recupera. Una línea en blanco separa párrafos y las líneas que empiezan con «- » forman una lista. Las
**observaciones y conclusiones del profesional** salen en la sección de resumen. Los **adjuntos** son imágenes (planos,
croquis, fotos) que se agregan, se renombran con doble clic, se reordenan y salen al final como Figura A1, A2...
Las imágenes se reducen a 1600 px de ancho, y el logo del cliente y los adjuntos no pueden sumar más de 8 MB.
""" + img("mem_textos", "Subpestaña Textos y adjuntos"), desplazar=0)
    doc.subseccion("Contenido y generación")
    doc.texto("""
Elija el nivel (completo o resumido), si lleva mapa de FS, tablas de dovelas, lista de figuras y de tablas,
limitaciones y adjuntos, y el papel de esta memoria (por omisión el del perfil). El nivel completo agrega al final
las tablas de dovelas de cada condición, en páginas horizontales.
""" + img("mem_contenido", "Subpestaña Contenido y generación"), desplazar=0)
    doc.subseccion("Un ejemplo")
    doc.texto("""
La portada lleva el logo de la empresa, el del cliente, los datos de la empresa, el bloque de firmas y la tabla de
revisiones. Esta portada es de una empresa ficticia y se generó con el script de la memoria de ejemplo; el PDF
completo está en el menú Ayuda.
""" + img("mem_ejemplo", "Portada de la memoria de ejemplo"), desplazar=0)

    doc.seccion("Atajos y trucos")
    doc.tabla(["Acción", "Atajo"], [
        ["Nuevo, abrir, guardar", "Ctrl+N, Ctrl+O, Ctrl+S"],
        ["Guardar como, salir", "Ctrl+Shift+S, Ctrl+Q"],
        ["Deshacer y rehacer", "Ctrl+Z, Ctrl+Y"],
        ["Datos del proyecto, materiales", "Ctrl+D, Ctrl+M"],
        ["Calcular", "F5"],
        ["Acercar o alejar el dibujo", "Rueda del mouse, Ctrl++ y Ctrl+-"],
        ["Desplazar el dibujo", "Botón central arrastrando"],
        ["Ajustar la vista", "Doble clic con el botón central, Ctrl+0"],
        ["Acciones de lo que hay bajo el cursor", "Clic derecho"],
        ["Terminar un trazo", "Enter o doble clic"],
        ["Cancelar un trazo o volver a Seleccionar", "Esc"],
        ["Borrar lo seleccionado", "Supr"],
        ["Insertar un vértice", "Doble clic sobre la línea seleccionada"],
    ], ["l", "l"], "Atajos del teclado y del mouse")
    doc.texto("""
**Unidades.** **Ver > Unidades**, o el botón de la barra de estado, cambia entre tonf, kN y kgf (siempre con
longitudes en m). Solo cambia la presentación: los datos se guardan y se calculan siempre en tonf y m. El cambio se
puede deshacer.

**Tema.** **Ver > Tema** alterna entre claro y oscuro. Las figuras de la memoria y las imágenes guardadas salen siempre
en claro.

**Paneles.** **Ver > Explorador** y **Ver > Panel derecho** los ocultan para ver más grande el dibujo.
""", desplazar=0)

    doc.seccion("Cómo leer los resultados")
    doc.texto("""
- **FS**: relación entre los momentos resistente y actuante de cada método. Un FS mayor que 1 indica equilibrio; la norma
  exige un mínimo mayor.
- **FS mínimo y margen**: el margen es FS / FS mínimo - 1. Es positivo cuando cumple.
- **Estados**: «cumple» (FS mayor o igual al mínimo), «no cumple» (FS menor que el mínimo pero no menor que 1) e
  «inestable» (FS menor que 1). «Sin resultado» indica que el método no encontró solución.
- **Veredicto**: el talud cumple solo si los dos métodos cumplen en las dos condiciones.
- **kh**: coeficiente sísmico horizontal de la condición pseudo-estática. En la condición temporal se aplica el
  porcentaje que fija cada norma.
- **Crítico en el borde de la grilla**: el círculo de menor FS quedó en el límite de la grilla de centros, así que
  puede haber uno peor fuera de ella. El panel de Resultados ofrece **Ampliar grilla y calcular de nuevo**.
""", desplazar=0)

    doc.seccion("Solución de problemas")
    doc.texto("""
- **El crítico queda en el borde.** Amplíe la grilla (botón del panel de Resultados o en el modo Análisis) y calcule
  de nuevo.
- **Un método dice "sin resultado".** El círculo no es válido o el método no convergió. Pruebe otra grilla, más
  tangencias o menos exigencia en la profundidad y el peso mínimos.
- **Aviso de agua sobre el terreno.** El nivel freático estaba por encima de la superficie; el programa lo recortó a
  la superficie. Revise la línea del nivel freático.
- **La memoria no se genera.** Necesita Tectonic. Si falta, el programa lo indica; el error completo queda en el
  registro del documento.
- **El programa no abre.** Los errores de arranque se guardan en `error.txt` dentro de la carpeta de datos.

**Dónde se guardan los datos.** La configuración (tema y unidades), los errores y el perfil de empresa (subcarpeta
`perfil`) están en la carpeta de datos del programa, `%LOCALAPPDATA%\\ZeroSlope`.

Los proyectos se guardan donde el usuario elija, con la extensión `.talud`.
""", desplazar=0)
    return doc.compilar(SALIDA)


if __name__ == "__main__":
    ruta = construir(capturar())
    print("PDF:", ruta)
