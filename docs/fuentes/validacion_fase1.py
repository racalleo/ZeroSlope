"""Genera docs/validacion/fase1.md: comparación del motor con el ejemplo de Maple y el informe de la PUCE.

Uso: python docs/fuentes/validacion_fase1.py
"""

from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ), str(RAIZ / "tests")]

from casos import CASO_MAPLE, KH_PUCE, PUCE_A, PUCE_B, PUCE_C  # noqa: E402
from taludes.motor import bishop, fellenius  # noqa: E402

FUENTE_MAPLE = "Maple Flow (ejemplo de 5 dovelas)"
FUENTE_MAPLE_PROPIA = "Cálculo propio con las fórmulas de las bases de cálculo"
FUENTE_PUCE = "Informe PUCE, tablas 10 a 21"
TOLERANCIA = 0.5  # %


def filas() -> list[tuple[str, str, str, float, str, float]]:
    m = CASO_MAPLE
    datos = [
        ("Maple", "Estático", "Bishop simplificado", m["bishop"], FUENTE_MAPLE, bishop(m["dovelas"], m["R"]).fs),
        ("Maple", "Estático", "Fellenius (clásica)", m["fellenius_clasica"], FUENTE_MAPLE_PROPIA,
         fellenius(m["dovelas"], m["R"]).fs),
        ("Maple", "Estático", "Fellenius (Hvorslev)", m["fellenius_hvorslev"], FUENTE_MAPLE_PROPIA,
         fellenius(m["dovelas"], m["R"], variante="hvorslev").fs),
    ]
    referencias = {
        "A": (PUCE_A, (PUCE_A["estatico"], PUCE_A["pseudo"]), (PUCE_A["estatico"], PUCE_A["pseudo"])),
        "B": (PUCE_B, (PUCE_B["estatico"], PUCE_B["pseudo"]), (PUCE_B["estatico"], PUCE_B["pseudo"])),
        "C": (PUCE_C, (PUCE_C["fellenius_estatico"], PUCE_C["fellenius_pseudo"]),
              (PUCE_C["bishop_estatico"], PUCE_C["bishop_pseudo"])),
    }
    for falla, (caso, ref_fel, ref_bis) in referencias.items():
        for j, (condicion, kh) in enumerate((("Estático", 0.0), ("Pseudo-estático", KH_PUCE))):
            args = dict(kh=kh, M_externo=caso["M_externo"])
            datos.append((f"PUCE falla {falla}", condicion, "Fellenius (Hvorslev)", ref_fel[j], FUENTE_PUCE,
                          fellenius(caso["dovelas"], caso["R"], variante="hvorslev", **args).fs))
            datos.append((f"PUCE falla {falla}", condicion, "Bishop simplificado", ref_bis[j], FUENTE_PUCE,
                          bishop(caso["dovelas"], caso["R"], **args).fs))
    return datos


def generar() -> tuple[str, float]:
    lineas = [
        "# Validación de la fase 1: motor con dovelas dadas",
        "",
        "Generado por `docs/fuentes/validacion_fase1.py`. Diferencia = (programa - referencia) / referencia · 100.",
        f"Criterio de aprobación: |diferencia| ≤ {TOLERANCIA} % (mismas dovelas).",
        "",
        "| Caso | Condición | Método | FS referencia | Fuente | FS programa | Diferencia (%) |",
        "|---|---|---|---|---|---|---|",
    ]
    maxima = 0.0
    for caso, condicion, metodo, ref, fuente, fs in filas():
        dif = (fs - ref) / ref * 100
        maxima = max(maxima, abs(dif))
        lineas.append(f"| {caso} | {condicion} | {metodo} | {ref:.4g} | {fuente} | {fs:.4f} | {dif:+.2f} |")
    lineas += [
        "",
        f"Diferencia máxima: {maxima:.2f} %. "
        + ("Todas dentro del criterio." if maxima <= TOLERANCIA else "HAY CASOS FUERA DEL CRITERIO."),
        "",
        "## Notas",
        "",
        "- Los datos de las dovelas (b, α, ΔL, W, c', φ', u, d) se tomaron de las tablas del informe de la PUCE.",
        f"- kh = {KH_PUCE} = 0.6 · Z 0.5 · Fa 1.12 (el informe lo muestra redondeado a 0.34; las fuerzas Fx de sus "
        "tablas corresponden a 0.336).",
        "- La carga de la torre entra como M_n/R solo en el denominador, como en el informe (modo de dovelas dadas).",
        "- El informe usa la variante de Fellenius con u·Δl·cos²α (Hvorslev). El programa usa por defecto la "
        "clásica u·Δl, más conservadora (falla C estática: 2.84 frente a 2.90).",
        "- Las diferencias vienen del redondeo a 2 decimales de los FS y de los datos del informe.",
        "",
        "## Referencia: GEO5 (tabla 22 del informe, no es criterio de aprobación)",
        "",
        "El informe comparó su cálculo manual con GEO5, que usa otra discretización y otra búsqueda. Según el diseño, "
        "esa comparación no se usa como criterio en esta fase.",
        "",
        "| Falla | Condición | Fellenius GEO5 | Bishop GEO5 |",
        "|---|---|---|---|",
        "| A | Estático | 2.06 | 2.06 |",
        "| A | Pseudo-estático | 0.92 | 0.92 |",
        "| B | Estático | 2.33 | 2.33 |",
        "| B | Pseudo-estático | 0.99 | 0.99 |",
        "| C | Estático | 2.90 | 2.92 |",
        "| C | Pseudo-estático | 1.09 | 1.11 |",
        "",
    ]
    return "\n".join(lineas), maxima


if __name__ == "__main__":
    texto, maxima = generar()
    salida = RAIZ / "docs" / "validacion" / "fase1.md"
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(texto, encoding="utf-8")
    print(f"{salida} - diferencia máxima {maxima:.2f} %")
    sys.exit(0 if maxima <= TOLERANCIA else 1)
