"""Genera docs/validacion/fase8_ruta_completa.md: los casos ACADS y Yamagami-Ueta por la ruta real del programa.

Camino: Proyecto -> calculo.ejecutar (el mismo de la ventana y de la memoria), con la norma Personalizada (kh y FS
mínimos puestos a mano), búsqueda por la grilla propuesta y 30 dovelas. Se compara con Slide2 (criterio 3 %) y, para
ACADS 1(c), con la búsqueda directa del motor de la fase 3 (criterio 1 %).
Uso: python docs/fuentes/validacion_fase8.py
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ), str(RAIZ / "tests")]

from casos_geometria import ACADS_1A, ACADS_1C, ACADS_1D, YAMAGAMI  # noqa: E402
from taludes import calculo  # noqa: E402
from taludes.motor import OpcionesBusqueda, buscar, grilla_propuesta  # noqa: E402
from taludes.proyecto import Proyecto  # noqa: E402

TOLERANCIA = 3.0          # % frente a Slide2
TOLERANCIA_FASE3 = 1.0    # % frente a la búsqueda directa de la fase 3
FUENTE = "Rocscience, RS2 Slope Stability Verification Manual, Part 1, problemas #1, #3, #4 y #17"

# (nombre, caso, kh de la pseudo-estática, FS mínimo estático, FS mínimo pseudo-estático)
CASOS = [
    ("ACADS 1(a)", ACADS_1A, 0.0, 1.5, 1.0),
    ("ACADS 1(c)", ACADS_1C, 0.0, 1.5, 1.0),
    ("ACADS 1(d)", ACADS_1D, 0.15, 1.3, 1.0),
    ("Yamagami-Ueta", YAMAGAMI, 0.0, 1.5, 1.0),
]


def proyecto_del_caso(caso: dict, kh: float, fs_est: float, fs_pse: float) -> Proyecto:
    """Proyecto con norma Personalizada (kh y FS mínimos a mano) equivalente al modelo del caso."""
    p = Proyecto.desde_modelo(caso["modelo"])
    p.poner_analisis(metodos=["bishop", "fellenius"])
    p.poner_norma("Personalizada")
    p.poner_sismo_dato("kh", kh)
    p.poner_sismo_dato("fs_estatico", fs_est)
    p.poner_sismo_dato("fs_pseudo", fs_pse)
    return p


def _centro(a) -> str:
    c = a.circulo
    return f"({c.xc:.1f}; {c.yc:.1f}), R = {c.R:.1f}"


def calcular() -> list[dict]:
    """Una fila por (caso, método con referencia de Slide2). Claves: caso, metodo, ref, fs, dif, fase3, dif3, centro,
    tiempo (s de `calculo.ejecutar` completo: estática y pseudo-estática)."""
    filas = []
    for nombre, caso, kh, fs_est, fs_pse in CASOS:
        p = proyecto_del_caso(caso, kh, fs_est, fs_pse)
        t0 = time.perf_counter()
        r = calculo.ejecutar(p)
        dt = time.perf_counter() - t0
        cond = r.pseudoestatico if kh > 0 else r.estatico
        directa = buscar(caso["modelo"], *grilla_propuesta(caso["modelo"]), OpcionesBusqueda(kh=kh))
        pares = [("Bishop simplificado", caso["slide2_bishop"], cond.critico_bishop,
                  cond.critico_bishop.bishop.fs, directa.critico_bishop.bishop.fs)]
        if "slide2_ordinario" in caso:
            pares.append(("Ordinario (Fellenius clásica)", caso["slide2_ordinario"], cond.critico_fellenius,
                          cond.critico_fellenius.fellenius.fs, directa.critico_fellenius.fellenius.fs))
        for metodo, ref, critico, fs, fs3 in pares:
            filas.append({"caso": nombre, "condicion": "Pseudo-estático (kh = %g)" % kh if kh > 0 else "Estático",
                          "metodo": metodo, "ref": ref, "fs": fs, "dif": (fs - ref) / ref * 100,
                          "fase3": fs3, "dif3": (fs - fs3) / fs3 * 100, "centro": _centro(critico), "tiempo": dt})
        print(f"{nombre}: {pares[0][3]:.3f} (Slide2 {pares[0][1]:.3f}), {dt:.1f} s")
    return filas


def generar(filas: list[dict] | None = None) -> tuple[str, float]:
    filas = filas if filas is not None else calcular()
    maxima = max(abs(f["dif"]) for f in filas)
    maxima3 = max(abs(f["dif3"]) for f in filas)
    lineas = [
        "# Validación de la fase 8: ruta completa del programa frente a Slide2",
        "",
        "Generado por `docs/fuentes/validacion_fase8.py`. Diferencia = (programa - referencia) / referencia · 100.",
        f"Criterio de aprobación: |diferencia| ≤ {TOLERANCIA:g} % frente a Slide2 y ≤ {TOLERANCIA_FASE3:g} % frente a "
        "la búsqueda directa del motor (fase 3).",
        f"Fuente de los casos y de Slide2: {FUENTE}.",
        "",
        "Camino: `Proyecto` y `calculo.ejecutar`, el mismo de la ventana y de la memoria. Norma Personalizada con kh y "
        "FS mínimos escritos a mano (kh = 0 para ACADS 1(a), ACADS 1(c) y Yamagami-Ueta; kh = 0.15 para ACADS 1(d)); "
        "los FS mínimos solo rotulan la verificación y no cambian el FS. Búsqueda con la grilla propuesta, "
        "refinamiento y 30 dovelas. Se toma la condición que corresponde a kh: estática si kh = 0 y pseudo-estática "
        "en ACADS 1(d).",
        "",
        "## Comparación con Slide2",
        "",
        "| Caso | Condición | Método | FS Slide2 | FS programa | Diferencia (%) | FS búsqueda directa (fase 3) | "
        "Diferencia (%) | Centro y radio | Cálculo completo (s) |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for f in filas:
        lineas.append(f"| {f['caso']} | {f['condicion']} | {f['metodo']} | {f['ref']:.3f} | {f['fs']:.3f} | "
                      f"{f['dif']:+.2f} | {f['fase3']:.3f} | {f['dif3']:+.2f} | {f['centro']} | {f['tiempo']:.1f} |")
    lineas += ["", "El tiempo es el de `calculo.ejecutar` completo: las dos pasadas (estática y pseudo-estática), con "
               "Fellenius y Bishop en cada círculo.", "",
               f"Diferencia máxima frente a Slide2: {maxima:.2f} %. Diferencia máxima frente a la búsqueda directa: "
               f"{maxima3:.2f} %.", ""]
    return "\n".join(lineas), maxima


if __name__ == "__main__":
    filas = calcular()
    texto, maxima = generar(filas)
    maxima3 = max(abs(f["dif3"]) for f in filas)
    salida = RAIZ / "docs" / "validacion" / "fase8_ruta_completa.md"
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(texto, encoding="utf-8")
    print(f"{salida} - diferencia máxima {maxima:.2f} %")
    sys.exit(0 if maxima <= TOLERANCIA and maxima3 <= TOLERANCIA_FASE3 else 1)
