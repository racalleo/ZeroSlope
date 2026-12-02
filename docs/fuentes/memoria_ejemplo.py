"""Genera docs/Memoria_ejemplo.pdf (y docs/Memoria_ejemplo_archivos/) con el proyecto de ejemplo calculado.

NEC (zona V, perfil D: valores cualquiera válidos), nivel completo. Necesita Tectonic. Qt real (figuras), nunca
QT_QPA_PLATFORM=offscreen. Uso: python docs/fuentes/memoria_ejemplo.py
"""

import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from taludes import calculo, memoria  # noqa: E402
from taludes.gui import figuras  # noqa: E402
from taludes.gui.app import crear_aplicacion  # noqa: E402
from taludes.proyecto import proyecto_ejemplo  # noqa: E402


def proyecto_de_la_memoria():
    p = proyecto_ejemplo()
    p.datos.update({"proyecto": "Talud de ejemplo", "ubicacion": "Quito, Ecuador", "cliente": "Cliente de ejemplo",
                    "calculista": "Ing. Responsable", "titulo_calculista": "Ing. Civil", "codigo": "P-001",
                    "numero_memoria": "MC-001", "revision": "0", "plano": "E-101", "revisor": "Ing. Revisor",
                    "notas": "Memoria de ejemplo generada con datos ficticios."})
    p.agregar_carga_distribuida(1.0, 9.0, 5.0)
    p.poner_sismo_dato("zona", "V")
    p.poner_sismo_dato("perfil", "D")
    return p


def main():
    crear_aplicacion()
    p = proyecto_de_la_memoria()
    resultado = calculo.ejecutar(p)
    opciones = memoria.OpcionesMemoria("completo")
    figs = figuras.generar_figuras(p, resultado, tempfile.mkdtemp(prefix="memoria_ejemplo_"), opciones)
    salida = RAIZ / "docs" / "Memoria_ejemplo.pdf"
    r = memoria.generar(p, resultado, str(salida), figs, opciones)
    print("PDF:", r.pdf)
    print("CUMPLE" if r.cumple else f"NO CUMPLE ({len(r.fallas)} observaciones)")


if __name__ == "__main__":
    main()
