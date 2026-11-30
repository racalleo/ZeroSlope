"""Genera docs/validacion/fase3.md: búsqueda del círculo crítico (grilla propuesta + refinamiento) frente a Slide2.

Casos ACADS 1(a), 1(c), 1(d) y Yamagami-Ueta, y prueba de rendimiento de 20 x 20 x 20 círculos sobre ACADS 1(c).
Uso: python docs/fuentes/validacion_fase3.py
"""

from __future__ import annotations

import re
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ), str(RAIZ / "tests")]

from casos_geometria import ACADS_1A, ACADS_1C, ACADS_1D, YAMAGAMI  # noqa: E402
from taludes.motor import (GrillaCentros, OpcionesBusqueda, Tangencias, buscar,  # noqa: E402
                           grilla_propuesta)

TOLERANCIA = 3.0        # %
LIMITE_RENDIMIENTO = 15.0   # s
FUENTE = "Rocscience, RS2 Slope Stability Verification Manual, Part 1, problemas #1, #3, #4 y #17"

CASOS = [
    ("ACADS 1(a)", ACADS_1A),
    ("ACADS 1(c)", ACADS_1C),
    ("ACADS 1(d)", ACADS_1D),
    ("Yamagami-Ueta", YAMAGAMI),
]


def _fase2() -> dict[tuple[str, str], str]:
    """FS del barrido de la fase 2 por (caso, método), leído de docs/validacion/fase2.md."""
    archivo = RAIZ / "docs" / "validacion" / "fase2.md"
    if not archivo.exists():
        return {}
    res = {}
    for linea in archivo.read_text(encoding="utf-8").splitlines():
        celdas = [c.strip() for c in linea.strip("|").split("|")]
        if len(celdas) == 6 and re.fullmatch(r"\d\.\d{3}", celdas[2]) and re.fullmatch(r"\d\.\d{3}", celdas[3]) \
                and celdas[1] in ("Bishop simplificado", "Ordinario (Fellenius clásica)") \
                and celdas[2] != "-" and not celdas[0].startswith("Caso"):
            res.setdefault((celdas[0], celdas[1]), celdas[3])
    return res


def _centro(a) -> str:
    c = a.circulo
    return f"({c.xc:.1f}; {c.yc:.1f}), R = {c.R:.1f}"


def rendimiento() -> tuple[int, float]:
    """20 x 20 centros x 20 niveles de tangencia sobre ACADS 1(c), ambos métodos, sin refinar."""
    t0 = time.perf_counter()
    r = buscar(ACADS_1C["modelo"], GrillaCentros(28, 48, 36, 56, 20, 20), Tangencias(21, 33, 20),
               OpcionesBusqueda(refinar=False))
    return r.evaluados, time.perf_counter() - t0


def generar() -> tuple[str, float, float]:
    previo = _fase2()
    lineas = [
        "# Validación de la fase 3: búsqueda del círculo crítico frente a Slide2",
        "",
        "Generado por `docs/fuentes/validacion_fase3.py`. Diferencia = (programa - referencia) / referencia · 100.",
        f"Criterio de aprobación: |diferencia| ≤ {TOLERANCIA:g} % frente a Slide2 y prueba de rendimiento en "
        f"≤ {LIMITE_RENDIMIENTO:g} s.",
        f"Fuente de los casos y de Slide2: {FUENTE}.",
        "",
        "Búsqueda: `grilla_propuesta` (15 x 15 centros, 15 niveles de tangencia) más refinamiento, 30 dovelas, "
        "profundidad mínima 0.5 m.",
        "",
        "## Comparación con Slide2",
        "",
        "| Caso | Método | FS Slide2 | FS programa | Diferencia (%) | FS barrido fase 2 | Centro y radio | Tiempo (s) |",
        "|---|---|---|---|---|---|---|---|",
    ]
    maxima = 0.0
    otros = ["", "## Fellenius sin referencia de Slide2", "",
             "| Caso | Método | FS programa | Centro y radio |", "|---|---|---|---|"]
    for nombre, caso in CASOS:
        m = caso["modelo"]
        grilla, tang = grilla_propuesta(m)
        t0 = time.perf_counter()
        r = buscar(m, grilla, tang, OpcionesBusqueda(kh=caso["kh"]))
        dt = time.perf_counter() - t0
        b = r.critico_bishop
        fs_b = b.bishop.fs
        d = (fs_b - caso["slide2_bishop"]) / caso["slide2_bishop"] * 100
        maxima = max(maxima, abs(d))
        lineas.append(f"| {nombre} | Bishop simplificado | {caso['slide2_bishop']:.3f} | {fs_b:.3f} | {d:+.2f} | "
                      f"{previo.get((nombre, 'Bishop simplificado'), '-')} | {_centro(b)} | {dt:.1f} |")
        f = r.critico_fellenius
        if "slide2_ordinario" in caso:
            d = (f.fellenius.fs - caso["slide2_ordinario"]) / caso["slide2_ordinario"] * 100
            maxima = max(maxima, abs(d))
            lineas.append(f"| {nombre} | Ordinario (Fellenius clásica) | {caso['slide2_ordinario']:.3f} | "
                          f"{f.fellenius.fs:.3f} | {d:+.2f} | "
                          f"{previo.get((nombre, 'Ordinario (Fellenius clásica)'), '-')} | {_centro(f)} | {dt:.1f} |")
        else:
            otros.append(f"| {nombre} | Fellenius (clásica) | {f.fellenius.fs:.3f} | {_centro(f)} |")
        print(f"{nombre}: Bishop {fs_b:.3f}, {r.evaluados} círculos, {dt:.1f} s")

    n, t = rendimiento()
    print(f"Rendimiento: {n} círculos en {t:.1f} s")
    lineas += otros
    lineas += ["", "## Rendimiento", "",
               "ACADS 1(c) (30 dovelas, Fellenius y Bishop en cada círculo): centros 20 x 20 en x de 28 a 48 y en y "
               "de 36 a 56; 20 niveles de tangencia de 21 a 33; sin refinamiento.", "",
               "| Círculos evaluados | Tiempo (s) | Límite (s) | ms por círculo |", "|---|---|---|---|",
               f"| {n} | {t:.1f} | {LIMITE_RENDIMIENTO:g} | {1000 * t / n:.2f} |",
               "", f"Diferencia máxima frente a Slide2: {maxima:.2f} %.", ""]
    return "\n".join(lineas), maxima, t


if __name__ == "__main__":
    texto, maxima, tiempo = generar()
    salida = RAIZ / "docs" / "validacion" / "fase3.md"
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(texto, encoding="utf-8")
    print(f"{salida} - diferencia máxima {maxima:.2f} %, rendimiento {tiempo:.1f} s")
    sys.exit(0 if maxima <= TOLERANCIA and tiempo <= LIMITE_RENDIMIENTO else 1)
