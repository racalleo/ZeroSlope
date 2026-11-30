"""Dibuja el modelo, el mapa de FS de Bishop de la grilla de centros y el círculo crítico (un PNG por caso).

Salida: docs/validacion/fase3_<caso>.png. Uso: python docs/fuentes/dibujo_fase3.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ), str(RAIZ / "tests")]

from casos_geometria import ACADS_1A, ACADS_1C, ACADS_1D, YAMAGAMI  # noqa: E402
from taludes.motor import OpcionesBusqueda, buscar, grilla_propuesta  # noqa: E402

VERDE = "#05B957"
COLORES = ["#E8D9B5", "#D2B48C", "#B8977A", "#9C7E64"]
CASOS = [("ACADS 1(a)", "acads_1a", ACADS_1A), ("ACADS 1(c)", "acads_1c", ACADS_1C),
         ("ACADS 1(d)", "acads_1d", ACADS_1D), ("Yamagami-Ueta", "yamagami", YAMAGAMI)]


def dibujar(nombre: str, caso: dict, resultado, salida: Path) -> None:
    m = caso["modelo"]
    sup = m.superficie
    n = 400
    xs = [sup.x_min + (sup.x_max - sup.x_min) * i / n for i in range(n + 1)]
    techos = [[sup.y_en(x) for x in xs]] + [[m.contacto_recortado(i, x) for x in xs] for i in range(len(m.contactos))]
    pisos = techos[1:] + [[m.y_fondo] * len(xs)]

    fig, ax = plt.subplots(figsize=(10, 7.5))
    for k, (arriba, abajo) in enumerate(zip(techos, pisos)):
        mat = m.materiales[k]
        etiqueta = f"{mat.nombre}: c' = {mat.c:g} kPa, φ' = {mat.phi:g}°, γ = {mat.gamma_nat:g} kN/m³"
        ax.fill_between(xs, abajo, arriba, color=COLORES[k % len(COLORES)], label=etiqueta, linewidth=0)
    for c in m.contactos:
        ax.plot(xs, [min(c.y_en(x), sup.y_en(x)) for x in xs], color="#6B5540", linewidth=0.8)
    ax.plot([p[0] for p in sup.puntos], [p[1] for p in sup.puntos], color="black", linewidth=2, label="Superficie")
    if m.nivel_freatico is not None:
        nf = m.nivel_freatico
        ax.plot([p[0] for p in nf.puntos], [p[1] for p in nf.puntos], color="#1F77B4", linestyle=":",
                linewidth=2, label="Nivel freático")

    # Mapa de FS: un punto por centro de la grilla, coloreado por el menor FS de Bishop de ese centro
    con = [c for c in resultado.mapa if c.fs_bishop is not None]
    sin = [c for c in resultado.mapa if c.fs_bishop is None]
    if sin:
        ax.scatter([c.xc for c in sin], [c.yc for c in sin], marker="x", s=14, color="#999999", linewidths=0.8,
                   label="Sin círculo válido")
    puntos = ax.scatter([c.xc for c in con], [c.yc for c in con], c=[c.fs_bishop for c in con], cmap="plasma_r",
                        vmin=min(c.fs_bishop for c in con), vmax=2.5 * min(c.fs_bishop for c in con), s=42, edgecolors="black", linewidths=0.4, zorder=5)
    barra = fig.colorbar(puntos, ax=ax, shrink=0.7, pad=0.02)
    barra.set_label("FS mínimo de Bishop por centro (la escala se corta en 2.5 veces el mínimo)")

    crit = resultado.critico_bishop
    circulo, d = crit.circulo, crit.discretizacion
    ya = lambda x: circulo.yc - math.sqrt(max(circulo.R ** 2 - (x - circulo.xc) ** 2, 0.0))
    arco_x = [d.x_entrada + (d.x_salida - d.x_entrada) * i / 200 for i in range(201)]
    ax.plot(arco_x, [ya(x) for x in arco_x], color=VERDE, linewidth=2.5, label="Círculo crítico (Bishop)", zorder=6)
    for b in d.bordes:
        ax.plot([b, b], [ya(b), sup.y_en(b)], color=VERDE, linewidth=0.7, zorder=6)
    ax.plot([circulo.xc], [circulo.yc], marker="+", color=VERDE, markersize=12, markeredgewidth=2, zorder=7)

    ax.set_aspect("equal")
    ax.set_xlim(sup.x_min, sup.x_max)
    ax.set_ylim(m.y_fondo, max(max(p[1] for p in sup.puntos), max(c.yc for c in resultado.mapa)) + 3)
    ax.set_xlabel("x (m)")
    ax.set_ylabel("y (m)")
    ax.set_title(f"{nombre} - FS Bishop = {crit.bishop.fs:.3f}", color="black", fontweight="bold")
    ax.legend(loc="lower right", fontsize=8, framealpha=0.9)
    fig.tight_layout()
    fig.savefig(salida, dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    carpeta = RAIZ / "docs" / "validacion"
    carpeta.mkdir(parents=True, exist_ok=True)
    for nombre, archivo, caso in CASOS:
        grilla, tang = grilla_propuesta(caso["modelo"])
        r = buscar(caso["modelo"], grilla, tang, OpcionesBusqueda(kh=caso["kh"]))
        salida = carpeta / f"fase3_{archivo}.png"
        dibujar(nombre, caso, r, salida)
        print(f"{salida} - FS Bishop {r.critico_bishop.bishop.fs:.3f}")
