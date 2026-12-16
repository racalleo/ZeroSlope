"""Genera docs/validacion/metodos_rigurosos.md: Janbu corregido, Spencer y Morgenstern-Price frente a Slide2.

Camino: Proyecto -> calculo.ejecutar con los cinco métodos (el mismo de la ventana y de la memoria), norma Personalizada
(kh y FS mínimos a mano), búsqueda con la grilla propuesta y 30 dovelas. Los valores de Slide2 son los de la tabla del
RS2 Slope Stability Verification Manual, Part 1 (problemas #1 a #4: ACADS 1(a), 1(c) y 1(d)). No se ajustó ningún
método ni tolerancia para acercarse a ellos: se informa la diferencia tal como sale.
Uso: python docs/fuentes/validacion_metodos_rigurosos.py
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ), str(RAIZ / "tests")]

from casos_geometria import ACADS_1A, ACADS_1C, ACADS_1D  # noqa: E402
from taludes import calculo  # noqa: E402
from taludes.motor import OpcionesBusqueda, buscar, grilla_propuesta  # noqa: E402
from taludes.proyecto import Proyecto  # noqa: E402

TOLERANCIA = 1.5     # % frente a Slide2 (objetivo del plan: 1 %)
FUENTE = ("Rocscience, RS2 Slope Stability Verification Manual, Part 1, problemas #1, #3 y #4 (ACADS 1(a), 1(c), "
          "1(d)); tabla de resultados de Bishop, Spencer, GLE/Morgenstern-Price y Janbu corregido")
METODOS = [("bishop", "Bishop simplificado"), ("fellenius", "Fellenius"), ("janbu", "Janbu corregido"),
           ("spencer", "Spencer"), ("mp", "Morgenstern-Price")]
# (nombre, caso, kh, FS de Slide2 por método)
CASOS = [
    ("ACADS 1(a)", ACADS_1A, 0.0, {"bishop": 0.987, "spencer": 0.986, "mp": 0.986, "janbu": 0.990}),
    ("ACADS 1(c)", ACADS_1C, 0.0, {"bishop": 1.405, "spencer": 1.375, "mp": 1.374, "janbu": 1.357}),
    ("ACADS 1(d)", ACADS_1D, 0.15, {"bishop": 1.015, "spencer": 0.991, "mp": 0.989, "janbu": 0.965}),
]


def proyecto_del_caso(caso: dict, kh: float) -> Proyecto:
    p = Proyecto.desde_modelo(caso["modelo"])
    p.poner_analisis(metodos=[m for m, _ in METODOS])
    p.poner_norma("Personalizada")
    p.poner_sismo_dato("kh", kh)
    p.poner_sismo_dato("fs_estatico", 1.5)
    p.poner_sismo_dato("fs_pseudo", 1.0)
    return p


def calcular() -> tuple[list[dict], list[dict]]:
    """(filas de comparación, filas de tiempos). Comparación: caso, metodo, ref, fs, dif, lam, f0, centro."""
    filas, tiempos = [], []
    for nombre, caso, kh, refs in CASOS:
        p = proyecto_del_caso(caso, kh)
        t0 = time.perf_counter()
        r = calculo.ejecutar(p)
        dt = time.perf_counter() - t0
        cond = r.pseudoestatico if kh > 0 else r.estatico
        for clave, nom in METODOS:
            crit = cond.critico(clave)
            res = crit.resultado(clave)
            c = crit.circulo
            ref = refs.get(clave)
            filas.append({"caso": nombre, "metodo": nom, "ref": ref, "fs": res.fs,
                          "dif": None if ref is None else (res.fs - ref) / ref * 100,
                          "lam": res.lam, "f0": res.f0, "centro": f"({c.xc:.1f}; {c.yc:.1f}), R = {c.R:.1f}"})
        modelo = caso["modelo"]
        g, t = grilla_propuesta(modelo)
        for etiqueta, metodos in (("Bishop y Morgenstern-Price", ("bishop", "mp")),
                                  ("Los cinco métodos", tuple(m for m, _ in METODOS))):
            t1 = time.perf_counter()
            b = buscar(modelo, g, t, OpcionesBusqueda(kh=kh, metodos=metodos))
            tiempos.append({"caso": nombre, "metodos": etiqueta, "segundos": time.perf_counter() - t1,
                            "evaluados": b.evaluados})
        print(f"{nombre}: calculo.ejecutar {dt:.1f} s")
    return filas, tiempos


def generar(filas: list[dict], tiempos: list[dict]) -> tuple[str, float]:
    comparados = [f for f in filas if f["dif"] is not None]
    maxima = max(abs(f["dif"]) for f in comparados)
    L = [
        "# Validación: Janbu corregido, Spencer y Morgenstern-Price frente a Slide2",
        "",
        "Generado por `docs/fuentes/validacion_metodos_rigurosos.py`. Diferencia = (programa - Slide2) / Slide2 x 100.",
        f"Fuente de los valores de Slide2: {FUENTE}.",
        "",
        "Camino: `Proyecto` y `calculo.ejecutar`, el mismo de la ventana y de la memoria, con los cinco métodos. Norma "
        "Personalizada con kh y FS mínimos a mano (kh = 0 en ACADS 1(a) y 1(c); kh = 0.15 en ACADS 1(d), condición "
        "pseudo-estática). Búsqueda con la grilla propuesta, refinamiento y 30 dovelas. Morgenstern-Price con la función "
        "de semiseno, la que usa Slide2 por omisión. No se ajustó ningún método ni tolerancia para acercarse a Slide2.",
        "",
        f"Criterio: |diferencia| <= {TOLERANCIA:g} % (el objetivo del plan era 1 %). Fellenius no tiene referencia en "
        "esta tabla.",
        "",
        "## Comparación con Slide2",
        "",
        "| Caso | Método | FS Slide2 | FS programa | Diferencia (%) | lambda | f0 | Centro y radio crítico |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for f in filas:
        ref = "-" if f["ref"] is None else f"{f['ref']:.3f}"
        dif = "-" if f["dif"] is None else f"{f['dif']:+.2f}"
        lam = "-" if f["lam"] is None else f"{f['lam']:.3f}"
        f0 = "-" if f["f0"] is None else f"{f['f0']:.3f}"
        L.append(f"| {f['caso']} | {f['metodo']} | {ref} | {f['fs']:.4f} | {dif} | {lam} | {f0} | {f['centro']} |")
    L += ["", f"Diferencia máxima frente a Slide2: {maxima:.2f} %.", "",
          "## Tiempos de la búsqueda (una condición, grilla propuesta)", "",
          "| Caso | Métodos | Círculos evaluados | Tiempo (s) |", "|---|---|---|---|"]
    for t in tiempos:
        L.append(f"| {t['caso']} | {t['metodos']} | {t['evaluados']} | {t['segundos']:.1f} |")
    L += ["", "El tiempo depende de la máquina y de su carga en ese momento; la comparación entre filas es la que "
          "interesa. Objetivo: menos de 60 s por condición con Bishop y Morgenstern-Price.", ""]
    return "\n".join(L), maxima


if __name__ == "__main__":
    filas, tiempos = calcular()
    texto, maxima = generar(filas, tiempos)
    salida = RAIZ / "docs" / "validacion" / "metodos_rigurosos.md"
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(texto, encoding="utf-8")
    print(f"{salida} - diferencia máxima {maxima:.2f} %")
    sys.exit(0 if maxima <= TOLERANCIA else 1)
