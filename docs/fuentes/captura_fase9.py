"""Capturas de la interfaz de la fase 9: 5 pestañas en tema claro y 2 en oscuro -> docs/validacion/fase9_*.png.

Qt real con WA_DontShowOnScreen y grab(): nunca QT_QPA_PLATFORM=offscreen.
Uso: python docs/fuentes/captura_fase9.py
"""

import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import app_captura as ac  # noqa: E402

SALIDA = ac.RAIZ / "docs" / "validacion"


def main():
    app, w = ac.preparar("claro")
    r = w.pestana_resultados
    ac.foto(app, w, SALIDA / "fase9_geometria_claro.png", pestana=w.pestana_geometria)
    ac.foto(app, w, SALIDA / "fase9_materiales_claro.png", pestana=w.pestana_materiales)
    ac.foto(app, w, SALIDA / "fase9_analisis_claro.png", pestana=w.pestana_analisis)
    ac.foto(app, w, SALIDA / "fase9_resumen_claro.png", pestana=r, subpestana=0)
    ac.foto(app, w, SALIDA / "fase9_circulo_claro.png", pestana=r, subpestana=1, condicion="pseudoestatico")
    ac.cerrar(app, w)

    app, w = ac.preparar("oscuro")
    r = w.pestana_resultados
    ac.foto(app, w, SALIDA / "fase9_geometria_oscuro.png", pestana=w.pestana_geometria)
    ac.foto(app, w, SALIDA / "fase9_resumen_oscuro.png", pestana=r, subpestana=0)
    ac.cerrar(app, w)


if __name__ == "__main__":
    main()
