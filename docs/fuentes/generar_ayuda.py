"""Regenera los tres PDF del menú Ayuda de ZeroSlope en taludes/ayuda/.

1. Validacion_ZeroSlope.pdf: validación numérica. Antes vuelve a ejecutar los scripts de validación 1, 2, 3 y 8 (la fase 2
   tarda ~2 min) y la suite de pruebas completa; si algo falla, el PDF no se genera.
2. Revision_normativa_ZeroSlope.pdf: valores y citas de cada norma, generados desde el código (revision_normativa.py).
3. Memoria_ejemplo.pdf: la memoria de ejemplo (docs/fuentes/memoria_ejemplo.py).

Necesita Tectonic. Uso: python docs/fuentes/generar_ayuda.py [--rapido]
  --rapido: no vuelve a ejecutar las validaciones ni la memoria de ejemplo (solo para probar el formato).
"""

from __future__ import annotations

import re
import subprocess
import sys
from collections import OrderedDict
from pathlib import Path

import shutil

sys.stdout.reconfigure(encoding="utf-8")
AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path[:0] = [str(RAIZ), str(AQUI)]

import revision_normativa  # noqa: E402
from latex_doc import DocumentoLatex  # noqa: E402
from taludes import memoria, version  # noqa: E402

VALIDACION = RAIZ / "docs" / "validacion"
AYUDA = RAIZ / "taludes" / "ayuda"
SCRIPTS_VALIDACION = ("validacion_fase1.py", "validacion_fase2.py", "validacion_fase3.py", "validacion_fase8.py",
                      "validacion_metodos_rigurosos.py")
FIGURAS_F2 = (("fase2_acads_1a.png", "ACADS 1(a)"), ("fase2_acads_1c.png", "ACADS 1(c)"),
              ("fase2_acads_1d.png", "ACADS 1(d)"), ("fase2_yamagami.png", "Yamagami-Ueta"))
FIGURAS_F3 = (("fase3_acads_1a.png", "ACADS 1(a)"), ("fase3_acads_1c.png", "ACADS 1(c)"),
              ("fase3_acads_1d.png", "ACADS 1(d)"), ("fase3_yamagami.png", "Yamagami-Ueta"))

# área de la suite -> prefijos de los archivos de prueba (el primero que coincide gana; el resto es "Otras")
AREAS = OrderedDict([
    ("Motor de cálculo (Fellenius, Bishop, Janbu, Spencer, Morgenstern-Price, modelo, cargas)",
     ("test_fellenius", "test_bishop", "test_gle", "test_modelo.py", "test_carga_externa")),
    ("Geometría y discretización", ("test_geometria", "test_dovelas", "test_analisis")),
    ("Búsqueda del círculo crítico", ("test_busqueda",)),
    ("Normas", ("test_normas",)),
    ("Capa de cálculo y formato", ("test_calculo", "test_formato", "test_metodos_elegidos")),
    ("Memoria PDF y figuras", ("test_memoria", "test_perfil", "test_proyecto_memoria", "test_gui_memoria", "test_gui_figuras")),
    ("Validación, ayuda y autoprueba", ("test_ruta_completa", "test_validacion_gle", "test_docs_latex", "test_ayuda", "test_autoprueba",
                                        "test_revision_normativa")),
    ("Interfaz y proyecto", ("test_gui", "test_lienzo", "test_herramientas", "test_vista", "test_documento",
                             "test_proyecto", "test_modelo_talud", "test_trabajo", "test_marca", "test_version",
                             "test_iconos", "test_tema", "test_tramas", "test_unidades")),
])


# --------------------------------------------------------------------------------------------- ejecuciones
def correr(args: list[str], etiqueta: str, timeout: int = 1800) -> subprocess.CompletedProcess:
    print("==>", etiqueta, flush=True)
    p = subprocess.run([sys.executable, *args], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=timeout)
    if p.returncode != 0:
        print(p.stdout[-2500:], p.stderr[-2500:])
        raise SystemExit(f"falló: {etiqueta}")
    return p


def suite() -> tuple[int, OrderedDict]:
    """Ejecuta `python -m pytest -q`; devuelve (pruebas aprobadas, pruebas por área). Sale si algo falla."""
    p = correr(["-m", "pytest", "-q"], "suite de pruebas completa")
    m = re.search(r"(\d+) passed", p.stdout)
    if not m or re.search(r"\d+ (failed|error)", p.stdout):
        raise SystemExit("la suite no pasó completa:\n" + p.stdout[-1500:])
    total = int(m.group(1))
    c = correr(["-m", "pytest", "--collect-only", "-q"], "conteo por archivo")
    por_archivo: dict[str, int] = {}
    for linea in c.stdout.splitlines():
        if "::" in linea:
            archivo = linea.split("::")[0].replace("\\", "/").split("/")[-1]
            por_archivo[archivo] = por_archivo.get(archivo, 0) + 1
    areas: OrderedDict = OrderedDict((a, 0) for a in AREAS)
    areas["Otras"] = 0
    for archivo, n in por_archivo.items():
        area = next((a for a, pref in AREAS.items() if archivo.startswith(pref)), "Otras")
        areas[area] += n
    if sum(areas.values()) != total:
        raise SystemExit(f"el conteo por área ({sum(areas.values())}) no coincide con las pruebas aprobadas ({total})")
    return total, OrderedDict((a, n) for a, n in areas.items() if n)


def diferencia_maxima(md: str) -> str:
    m = re.search(r"Diferencia máxima[^:]*:\s*([\d.]+) %", (VALIDACION / md).read_text(encoding="utf-8"))
    if not m:
        raise SystemExit(f"no se encontró la diferencia máxima en {md}")
    return m.group(1)


def limitaciones_del_motor() -> list[str]:
    """Pendientes del motor que afectan al cálculo, leídos de CLAUDE.md (sección Pendientes conocidos)."""
    lineas = (RAIZ / "CLAUDE.md").read_text(encoding="utf-8").splitlines()
    i = next(k for k, ln in enumerate(lineas) if ln.startswith("- **Motor (menores):**"))
    out = []
    for ln in lineas[i + 1:]:
        if not ln.startswith("  - "):
            break
        out.append(ln[4:].strip().rstrip(".;:,"))
    return out


# --------------------------------------------------------------------------------------------- PDF 1
def validacion(total: int, areas: dict, salida: Path) -> Path:
    doc = DocumentoLatex("Validación numérica", "Resultados del programa frente a casos publicados",
                         [("Contenido", "Motor, geometría, búsqueda y ruta completa del programa"),
                          ("Referencias", "Rocscience (Slide2), ACADS, Yamagami-Ueta, informe PUCE, Maple Flow")])
    doc.seccion("Introducción")
    doc.texto("""
Este documento muestra cómo se validó el cálculo del programa. Cada resultado se compara con un caso publicado y se
reporta la diferencia porcentual:

**Diferencia = (programa - referencia) / referencia · 100**

Criterios de aprobación:

- hasta 0.5 % cuando el programa usa las mismas dovelas que la referencia (el motor solo);
- hasta 3 % frente a otros programas (Slide2), porque la discretización y la búsqueda del círculo son distintas; cada
  diferencia se explica en su sección.

Alcance: superficies de falla circulares, métodos de Fellenius, Bishop simplificado, Janbu corregido, Spencer y
Morgenstern-Price, sin grieta de tracción ni
refuerzo. Las cifras de las tablas se generan con los mismos scripts del repositorio; no se transcribieron a mano.
""", desplazar=0)

    doc.seccion("Motor con dovelas dadas")
    doc.texto("Se alimenta el motor con las dovelas publicadas (ejemplo Maple y fallas A, B y C del informe de la PUCE) "
              "para aislar el cálculo de los métodos de la geometría.", desplazar=0)
    doc.archivo_md(VALIDACION / "fase1.md", desplazar=0, sin_titulo=True)

    doc.seccion("Geometría y discretización")
    doc.texto("El programa genera las dovelas a partir del perfil, los estratos y el círculo, y se compara con Slide2 "
              "en cuatro problemas de la literatura.", desplazar=0)
    doc.archivo_md(VALIDACION / "fase2.md", desplazar=0, sin_titulo=True)
    for archivo, caso in FIGURAS_F2:
        doc.texto(f"![{caso}: modelo, círculo de menor FS de Bishop del barrido y sus dovelas]({archivo})",
                  VALIDACION, 0)

    doc.seccion("Búsqueda del círculo crítico")
    doc.texto("El programa busca solo el círculo de menor FS (grilla de centros, niveles de tangencia y "
              "refinamiento).", desplazar=0)
    doc.archivo_md(VALIDACION / "fase3.md", desplazar=0, sin_titulo=True)
    for archivo, caso in FIGURAS_F3:
        doc.texto(f"![{caso}: mapa de FS de Bishop de la grilla de centros y círculo crítico]({archivo})",
                  VALIDACION, 0)

    doc.seccion("Ruta completa del programa")
    doc.texto("Los mismos cuatro casos, ejecutados por el camino real del usuario.", desplazar=0)
    doc.archivo_md(VALIDACION / "fase8_ruta_completa.md", desplazar=0, sin_titulo=True)

    doc.seccion("Janbu corregido, Spencer y Morgenstern-Price")
    doc.texto("Los tres métodos rigurosos, con los cinco métodos calculados por el camino real del usuario, frente a los "
              "valores de Slide2 de ACADS 1(a), 1(c) y 1(d). No se ajustó ningún método ni tolerancia para acercarse "
              "a Slide2.", desplazar=0)
    doc.archivo_md(VALIDACION / "metodos_rigurosos.md", desplazar=0, sin_titulo=True)

    doc.seccion("Pruebas automáticas")
    doc.texto(f"La suite del programa tiene **{total} pruebas** y todas pasan "
              "(`python -m pytest -q`). Distribución por área:", desplazar=0)
    doc.tabla(["Área", "Pruebas"], [[a, n] for a, n in areas.items()] + [["Total", total]], ["l", "c"])

    doc.salto()
    doc.seccion("Conclusiones")
    filas = [
        ["Motor con dovelas dadas", "informe PUCE y Maple", diferencia_maxima("fase1.md"), "0.5"],
        ["Geometría y discretización", "Slide2", diferencia_maxima("fase2.md"), "3"],
        ["Búsqueda del círculo crítico", "Slide2", diferencia_maxima("fase3.md"), "3"],
        ["Ruta completa del programa", "Slide2", diferencia_maxima("fase8_ruta_completa.md"), "3"],
        ["Janbu, Spencer y Morgenstern-Price", "Slide2", diferencia_maxima("metodos_rigurosos.md"), "1.5"],
    ]
    doc.tabla(["Bloque", "Referencia", "Diferencia máxima (%)", "Criterio (%)"], filas, ["l", "l", "c", "c"])
    doc.texto("**Limitaciones conocidas**\n\n"
              "- Solo superficies circulares; sin grieta de tracción ni refuerzo.\n"
              + "".join(f"- {t[0].upper() + t[1:]}.\n" for t in limitaciones_del_motor()), desplazar=0)
    return doc.compilar(salida)


# --------------------------------------------------------------------------------------------- PDF 2
def revision(salida: Path) -> Path:
    doc = DocumentoLatex("Revisión normativa", "Valores y citas de cada norma tal como los usa el programa",
                         [("Normas", "NEC (Ecuador), NSR-10 (Colombia), CE.020 (Perú) y Personalizada")])
    revision_normativa.construir(doc)
    return doc.compilar(salida)


# --------------------------------------------------------------------------------------------- principal
def main() -> None:
    rapido = "--rapido" in sys.argv
    if memoria.buscar_tectonic() is None:
        raise SystemExit("No se encontró Tectonic (defina la variable TECTONIC).")
    AYUDA.mkdir(parents=True, exist_ok=True)
    if not rapido:
        for script in SCRIPTS_VALIDACION:
            correr([str(AQUI / script)], script)
    total, areas = suite()
    print(f"suite: {total} pruebas", dict(areas))
    print("PDF:", validacion(total, areas, AYUDA / "Validacion_ZeroSlope.pdf"))
    print("PDF:", revision(AYUDA / "Revision_normativa_ZeroSlope.pdf"))
    if not rapido:
        correr([str(AQUI / "memoria_ejemplo.py")], "memoria de ejemplo")
    shutil.copy(RAIZ / "docs" / "Memoria_ejemplo.pdf", AYUDA / "Memoria_ejemplo.pdf")
    print("PDF:", AYUDA / "Memoria_ejemplo.pdf")
    print(version.PRODUCTO, "ayuda lista en", AYUDA)


if __name__ == "__main__":
    main()
