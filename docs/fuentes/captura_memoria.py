"""Capturas de las cuatro subpestañas de Memoria (claro y una en oscuro) -> docs/validacion/memoria_*.png.

Usa un perfil de empresa FICTICIO en una carpeta temporal: nunca toca el perfil real del usuario.
Qt real con WA_DontShowOnScreen y grab(): nunca QT_QPA_PLATFORM=offscreen.
Uso: python docs/fuentes/captura_memoria.py
"""

import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import app_captura as ac  # noqa: E402

SALIDA = ac.RAIZ / "docs" / "validacion"
NOMBRES = ("empresa", "documento", "textos", "contenido")


def capturar(app, w, sufijo: str, indices=range(4)) -> list[Path]:
    m = w.pestana_memoria
    w.pestanas.setCurrentWidget(m)
    rutas = []
    for i in indices:
        m.subpestanas.setCurrentIndex(i)
        destino = SALIDA / f"memoria_{NOMBRES[i]}_{sufijo}.png"
        ac.foto(app, w, destino, pestana=m)
        rutas.append(destino)
    return rutas


def main():
    app, w = ac.preparar("claro")
    ac.completar_memoria(w)
    capturar(app, w, "claro")
    ac.cerrar(app, w)
    app, w = ac.preparar("oscuro")
    ac.completar_memoria(w)
    capturar(app, w, "oscuro", indices=[0])
    ac.cerrar(app, w)


if __name__ == "__main__":
    main()
