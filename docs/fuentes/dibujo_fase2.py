"""Dibuja el modelo, el círculo de menor FS de Bishop del barrido y sus dovelas (un PNG por caso).

Salida: docs/validacion/fase2_<caso>.png. Uso: python docs/fuentes/dibujo_fase2.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ), str(RAIZ / "tests"), str(Path(__file__).resolve().parent)]

from taludes.motor import analizar_circulo  # noqa: E402
from validacion_fase2 import CASOS, barrido  # noqa: E402

VERDE = "#05B957"
COLORES = ["#E8D9B5", "#D2B48C", "#B8977A", "#9C7E64"]
ARCHIVOS = {"ACADS 1(a)": "acads_1a", "ACADS 1(c)": "acads_1c", "ACADS 1(d)": "acads_1d",
            "Yamagami-Ueta": "yamagami"}


def dibujar(nombre: str, caso: dict, circulo, fs: float, salida: Path) -> None:
    m = caso["modelo"]
    sup = m.superficie
    n = 400
    xs = [sup.x_min + (sup.x_max - sup.x_min) * i / n for i in range(n + 1)]
    techos = [[sup.y_en(x) for x in xs]] + [[m.contacto_recortado(i, x) for x in xs] for i in range(len(m.contactos))]
    pisos = techos[1:] + [[m.y_fondo] * len(xs)]

    fig, ax = plt.subplots(figsize=(10, 6.5))
    for k, (arriba, abajo) in enumerate(zip(techos, pisos)):
        mat = m.materiales[k]
        etiqueta = (f"{mat.nombre}: c' = {mat.c:g} kPa, φ' = {mat.phi:g}°, "
                    f"γ = {mat.gamma_nat:g} kN/m³")
        ax.fill_between(xs, abajo, arriba, color=COLORES[k % len(COLORES)], label=etiqueta, linewidth=0)
    for c in m.contactos:
        ax.plot(xs, [min(c.y_en(x), sup.y_en(x)) for x in xs], color="#6B5540", linewidth=0.8)
    ax.plot([p[0] for p in sup.puntos], [p[1] for p in sup.puntos], color="black", linewidth=2, label="Superficie")
    if m.nivel_freatico is not None:
        nf = m.nivel_freatico
        ax.plot([p[0] for p in nf.puntos], [p[1] for p in nf.puntos], color="#1F77B4", linestyle=":",
                linewidth=2, label="Nivel freático")

    a = analizar_circulo(m, circulo, kh=caso["kh"])
    d = a.discretizacion
    arco_x = [d.x_entrada + (d.x_salida - d.x_entrada) * i / 200 for i in range(201)]
    ya = lambda x: circulo.yc - math.sqrt(max(circulo.R ** 2 - (x - circulo.xc) ** 2, 0.0))
    ax.plot(arco_x, [ya(x) for x in arco_x], color=VERDE, linewidth=2.5, label="Círculo crítico (Bishop)")
    for b in d.bordes:
        ax.plot([b, b], [ya(b), sup.y_en(b)], color=VERDE, linewidth=0.7)
    ax.plot([circulo.xc], [circulo.yc], marker="+", color=VERDE, markersize=10)

    ax.set_aspect("equal")
    ax.set_xlim(sup.x_min, sup.x_max)
    ax.set_ylim(m.y_fondo, max(p[1] for p in sup.puntos) + 4)
    ax.set_xlabel("x (m)")
    ax.set_ylabel("y (m)")
    ax.set_title(f"{nombre} - FS Bishop = {fs:.3f}", color="black", fontweight="bold")
    ax.legend(loc="upper left", fontsize=8, framealpha=0.9)
    fig.tight_layout()
    fig.savefig(salida, dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    carpeta = RAIZ / "docs" / "validacion"
    carpeta.mkdir(parents=True, exist_ok=True)
    for nombre, caso, x_pie, x_cresta, y_cresta in CASOS:
        fs, circulo = barrido(caso, x_pie, x_cresta, y_cresta)["bishop"]
        salida = carpeta / f"fase2_{ARCHIVOS[nombre]}.png"
        dibujar(nombre, caso, circulo, fs, salida)
        print(f"{salida} - FS Bishop {fs:.3f}")
