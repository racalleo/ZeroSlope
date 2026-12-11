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
    app, w = ac.preparar("claro")
    r = w.pestana_resultados
    rutas: dict[str, Path] = {}

    def f(clave, **kw):
        rutas[clave] = CAPTURAS / f"manual_{clave}.png"
        ac.foto(app, w, rutas[clave], **kw)

    d = w.dialogo_proyecto
    d.show()
    app.processEvents()
    rutas["datos"] = CAPTURAS / "manual_datos.png"
    ac.foto(app, w, rutas["datos"], widget=d)
    d.hide()
    f("geometria", pestana=w.pestana_geometria)
    f("materiales", pestana=w.pestana_materiales)
    f("sismo", pestana=w.pestana_sismo)
    f("analisis", pestana=w.pestana_analisis)
    f("resumen", pestana=r, subpestana=0)
    f("circulo", pestana=r, subpestana=1, condicion="pseudoestatico")
    f("dovelas", pestana=r, subpestana=2)
    f("mapa", pestana=r, subpestana=r.indice_mapa, condicion="estatico")
    f("memoria", pestana=w.pestana_memoria)
    ac.cerrar(app, w)
    return rutas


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

- Superficies de falla circulares, con los métodos de Fellenius (variante clásica o de Hvorslev) y de Bishop simplificado.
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

    doc.seccion("Primer proyecto en 7 pasos")
    doc.texto("El programa abre con un proyecto de ejemplo. Conviene recorrerlo una vez antes de ingresar un talud propio.",
              desplazar=0)
    doc.subseccion("Datos del proyecto")
    doc.texto("""
Al iniciar, y con **Archivo > Datos del proyecto** (Ctrl+D), se abre el diálogo con el nombre, la ubicación, el cliente
y el calculista, además del país, la norma y la condición de diseño (permanente o temporal). Los cambios se aplican de
inmediato.
""" + img("datos", "Diálogo Datos del proyecto"), desplazar=0)
    doc.subseccion("Geometría")
    doc.texto("""
En la pestaña **Geometría** se dibuja el terreno con el mouse y se edita en la tabla de coordenadas: ambas vistas
están sincronizadas. Con las herramientas de la barra se trazan la superficie, los contactos entre estratos, el nivel
freático y las cargas puntuales o distribuidas. El ajuste a la grilla (casilla inferior, con su paso) ayuda a
colocar los puntos; **Ctrl+Z** deshace y **Ctrl+Y** rehace.
""" + img("geometria", "Pestaña Geometría: dibujo y tablas"), desplazar=0)
    doc.subseccion("Materiales")
    doc.texto("""
En **Materiales** se define cada suelo: pesos unitarios natural y saturado, cohesión efectiva c' y ángulo de fricción
efectivo φ'. Cada material tiene un color y una trama (arena, arcilla, limo, grava, relleno, roca o turba) que se
dibuja sobre el estrato y en la leyenda del dibujo. Se asigna un material a cada estrato, de arriba hacia abajo.
""" + img("materiales", "Pestaña Materiales con colores y tramas"), desplazar=0)
    doc.subseccion("Sismo y norma")
    doc.texto("""
La pestaña **Sismo** muestra los datos que pide la norma (zona, perfil de suelo y otros), calcula el coeficiente
sísmico horizontal kh con el paso a paso y la cita de la norma, permite fijar el coeficiente vertical kv y presenta
los FS mínimos de cada condición.
""" + img("sismo", "Pestaña Sismo"), desplazar=0)
    doc.subseccion("Análisis")
    doc.texto("""
En **Análisis** se elige entre buscar el círculo crítico o analizar un círculo definido. En la búsqueda se ajustan la
grilla de centros y los niveles de tangencia, que también se arrastran en el dibujo. Las opciones incluyen el número de
dovelas, la variante de Fellenius, la profundidad mínima, el peso mínimo y el refinamiento alrededor del crítico.
El botón **Calcular** corre el análisis en segundo plano; se puede cancelar.
""" + img("analisis", "Pestaña Análisis con la grilla de centros"), desplazar=0)
    doc.subseccion("Resultados")
    doc.texto("""
**Resultados** tiene cuatro vistas: el **Resumen** con el veredicto, el estado de cada condición y los avisos; el
**Círculo crítico**, con el arco de falla dibujado sobre el talud y la opción de guardar la imagen; las **Dovelas**,
con la tabla completa y sus totales; y el **Mapa de FS**, que muestra el FS de cada centro de la grilla (solo en modo
búsqueda).
""" + img("resumen", "Resumen de resultados con el veredicto") + img("circulo", "Círculo crítico")
        + img("dovelas", "Tabla de dovelas") + img("mapa", "Mapa de FS por centro de la grilla"), desplazar=0)
    doc.subseccion("Memoria de cálculo")
    doc.texto("""
En **Memoria** se completan los datos del documento (código, número, revisión, plano, registro y revisor), se elige el
nivel (completo o resumido) y se pulsa **Generar memoria**. El PDF incluye los datos, las fórmulas, las figuras y las
tablas, y se compila con Tectonic. La memoria usa los resultados ya calculados: si cambió el proyecto, calcule de
nuevo antes de generarla.
""" + img("memoria", "Pestaña Memoria"), desplazar=0)

    doc.seccion("Atajos y trucos")
    doc.tabla(["Acción", "Atajo"], [
        ["Nuevo, abrir, guardar", "Ctrl+N, Ctrl+O, Ctrl+S"],
        ["Guardar como, salir", "Ctrl+Shift+S, Ctrl+Q"],
        ["Deshacer y rehacer", "Ctrl+Z, Ctrl+Y"],
        ["Datos del proyecto", "Ctrl+D"],
        ["Acercar o alejar el dibujo", "Rueda del mouse"],
        ["Desplazar el dibujo", "Botón central arrastrando"],
        ["Terminar un trazo", "Enter o doble clic"],
        ["Cancelar un trazo o volver a Seleccionar", "Esc"],
        ["Borrar lo seleccionado", "Supr"],
        ["Insertar un vértice", "Doble clic sobre la línea seleccionada"],
    ], ["l", "l"], "Atajos del teclado y del mouse")
    doc.texto("""
**Unidades.** El botón de la esquina inferior derecha de la ventana cambia entre tonf, kN y kgf (siempre con
longitudes en m). Solo cambia la presentación: los datos se guardan y se calculan siempre en tonf y m. El cambio se
puede deshacer.

**Tema.** **Ver > Tema** alterna entre claro y oscuro. Las figuras de la memoria y las imágenes guardadas salen siempre
en claro.

**Guardar imagen.** En la vista Círculo crítico, el botón Guardar imagen exporta el dibujo en PNG.
""", desplazar=0)

    doc.seccion("Cómo leer los resultados")
    doc.texto("""
- **FS**: relación entre los momentos resistente y actuante de cada método. Un FS mayor que 1 indica equilibrio; la norma
  exige un mínimo mayor.
- **FS mínimo y margen**: el margen es FS / FS mínimo - 1. Es positivo cuando cumple.
- **Estados**: *cumple* (FS mayor o igual al mínimo), *no cumple* (FS menor que el mínimo pero no menor que 1) e
  *inestable* (FS menor que 1). *Sin resultado* indica que el método no encontró solución.
- **Veredicto**: el talud cumple solo si los dos métodos cumplen en las dos condiciones.
- **kh**: coeficiente sísmico horizontal de la condición pseudo-estática. En la condición temporal se aplica el
  porcentaje que fija cada norma.
- **Crítico en el borde de la grilla**: el círculo de menor FS quedó en el límite de la grilla de centros, así que
  puede haber uno peor fuera de ella. El Resumen ofrece **Ampliar grilla y calcular de nuevo**.
""", desplazar=0)

    doc.seccion("Solución de problemas")
    doc.texto("""
- **El crítico queda en el borde.** Amplíe la grilla (botón del Resumen o en la pestaña Análisis) y calcule de nuevo.
- **Un método dice "sin resultado".** El círculo no es válido o Bishop no convergió. Pruebe otra grilla, más
  tangencias o menos exigencia en la profundidad y el peso mínimos.
- **Aviso de agua sobre el terreno.** El nivel freático estaba por encima de la superficie; el programa lo recortó a
  la superficie. Revise la línea del nivel freático.
- **La memoria no se genera.** Necesita Tectonic. Si falta, el programa lo indica; el error completo queda en el
  registro del documento.
- **El programa no abre.** Los errores de arranque se guardan en `error.txt` dentro de la carpeta de datos.

**Dónde se guardan los datos.** La configuración (tema y unidades) y los errores están en
`%LOCALAPPDATA%\\ZeroSlope`. Los proyectos se guardan donde el usuario elija, con la extensión `.talud`.
""", desplazar=0)
    return doc.compilar(SALIDA)


if __name__ == "__main__":
    ruta = construir(capturar())
    print("PDF:", ruta)
