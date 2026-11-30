"""Genera docs/validacion/fase2.md: barrido grueso de círculos frente a Slide2 en los casos ACADS y Yamagami-Ueta.

No es la búsqueda de la fase 3: es una grilla de centros y radios tangentes a niveles, solo para validar la
discretización. Uso: python docs/fuentes/validacion_fase2.py
"""

from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ), str(RAIZ / "tests")]

from casos_geometria import ACADS_1A, ACADS_1C, ACADS_1D, YAMAGAMI  # noqa: E402
from taludes.motor import Circulo, analizar_circulo  # noqa: E402

TOLERANCIA = 3.0  # %
FUENTE = "Rocscience, RS2 Slope Stability Verification Manual, Part 1, problemas #1, #3, #4 y #17"

# nombre, caso, x_pie, x_cresta, y_cresta
CASOS = [
    ("ACADS 1(a)", ACADS_1A, 30.0, 50.0, 35.0),
    ("ACADS 1(c)", ACADS_1C, 30.0, 50.0, 35.0),
    ("ACADS 1(d)", ACADS_1D, 30.0, 50.0, 35.0),
    ("Yamagami-Ueta", YAMAGAMI, 5.0, 15.0, 10.0),
]


def circulos(caso, x_pie: float, x_cresta: float, y_cresta: float, paso_centro: float = 1.0):
    """Centros en grilla y radios tangentes a niveles cada 0.5 m entre el fondo y la cresta."""
    y_fondo = caso["modelo"].y_fondo
    nx = int(round((x_cresta - x_pie + 20) / paso_centro))
    ny = int(round(29 / paso_centro))
    niveles = [y_fondo + 0.5 * k for k in range(1, int(round((y_cresta - 0.5 - y_fondo) / 0.5)) + 1)]
    for i in range(nx + 1):
        xc = x_pie - 10 + i * paso_centro
        for j in range(ny + 1):
            yc = y_cresta + 1 + j * paso_centro
            for yt in niveles:
                yield Circulo(xc, yc, yc - yt)


def barrido(caso, x_pie: float, x_cresta: float, y_cresta: float):
    """Devuelve {"bishop": (fs, circulo), "fellenius": (fs, circulo), "validos": n} con los mínimos del barrido."""
    mejor = {"bishop": (float("inf"), None), "fellenius": (float("inf"), None)}
    validos = 0
    for c in circulos(caso, x_pie, x_cresta, y_cresta):
        a = analizar_circulo(caso["modelo"], c, kh=caso["kh"])
        if not a.discretizacion.valida:
            continue
        validos += 1
        for clave, res in (("bishop", a.bishop), ("fellenius", a.fellenius)):
            if res.fs is not None and res.fs < mejor[clave][0]:
                mejor[clave] = (res.fs, c)
    return {**mejor, "validos": validos}


def _centro(c: Circulo) -> str:
    return f"({c.xc:.1f}; {c.yc:.1f}), R = {c.R:.1f}"


def generar() -> tuple[str, float]:
    lineas = [
        "# Validación de la fase 2: discretización automática frente a Slide2",
        "",
        "Generado por `docs/fuentes/validacion_fase2.py`. Diferencia = (programa - referencia) / referencia · 100.",
        f"Criterio de aprobación: |diferencia| ≤ {TOLERANCIA:g} % frente a Slide2 (la discretización y la búsqueda "
        "son distintas).",
        f"Fuente de los casos y de Slide2: {FUENTE}.",
        "",
        "Barrido grueso (no es la búsqueda de la fase 3): centros en grilla de 1 m en x desde x_pie - 10 hasta "
        "x_cresta + 10 y en y desde y_cresta + 1 hasta y_cresta + 30; radios tangentes a niveles cada 0.5 m entre "
        "y_fondo + 0.5 y y_cresta - 0.5; 30 dovelas.",
        "",
        "## Comparación con Slide2",
        "",
        "| Caso | Método | FS Slide2 | FS programa | Diferencia (%) | Centro y radio |",
        "|---|---|---|---|---|---|",
    ]
    extra = ["", "## Fellenius sin referencia de Slide2 y otras referencias (no son criterio de aprobación)", "",
             "| Caso | Método | Referencia | FS referencia | FS programa | Diferencia (%) |", "|---|---|---|---|---|---|"]
    maxima = 0.0
    for nombre, caso, x_pie, x_cresta, y_cresta in CASOS:
        r = barrido(caso, x_pie, x_cresta, y_cresta)
        fs_b, c_b = r["bishop"]
        fs_f, c_f = r["fellenius"]
        d = (fs_b - caso["slide2_bishop"]) / caso["slide2_bishop"] * 100
        maxima = max(maxima, abs(d))
        lineas.append(f"| {nombre} | Bishop simplificado | {caso['slide2_bishop']:.3f} | {fs_b:.3f} | {d:+.2f} | "
                      f"{_centro(c_b)} |")
        if "slide2_ordinario" in caso:
            d = (fs_f - caso["slide2_ordinario"]) / caso["slide2_ordinario"] * 100
            maxima = max(maxima, abs(d))
            lineas.append(f"| {nombre} | Ordinario (Fellenius clásica) | {caso['slide2_ordinario']:.3f} | {fs_f:.3f} | "
                          f"{d:+.2f} | {_centro(c_f)} |")
        else:
            extra.append(f"| {nombre} | Fellenius (clásica) | sin referencia | - | {fs_f:.3f} | - |")
        for clave, etiqueta, metodo, fs in (("referee", "Referee ACADS", "Bishop simplificado", fs_b),
                                            ("yamagami_bishop", "Yamagami-Ueta", "Bishop simplificado", fs_b),
                                            ("yamagami_ordinario", "Yamagami-Ueta", "Ordinario", fs_f)):
            if clave in caso:
                d = (fs - caso[clave]) / caso[clave] * 100
                extra.append(f"| {nombre} | {metodo} | {etiqueta} | {caso[clave]:.3f} | {fs:.3f} | {d:+.2f} |")
    lineas += extra
    lineas += ["", f"Diferencia máxima frente a Slide2: {maxima:.2f} %.", ""]
    return "\n".join(lineas), maxima


if __name__ == "__main__":
    texto, maxima = generar()
    salida = RAIZ / "docs" / "validacion" / "fase2.md"
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(texto, encoding="utf-8")
    print(f"{salida} - diferencia máxima {maxima:.2f} %")
    sys.exit(0 if maxima <= TOLERANCIA else 1)
