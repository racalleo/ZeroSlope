"""Captura de la pestaña Memoria (fase 7) en docs/validacion/fase7_pestana_memoria.png.

Qt real con WA_DontShowOnScreen y grab(): nunca QT_QPA_PLATFORM=offscreen.
Uso: python docs/fuentes/captura_fase7.py
"""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from PySide6.QtCore import Qt  # noqa: E402

from memoria_ejemplo import proyecto_de_la_memoria  # noqa: E402
from taludes import calculo  # noqa: E402
from taludes.documento import Documento  # noqa: E402
from taludes.gui.app import App, crear_aplicacion  # noqa: E402

SALIDA = RAIZ / "docs" / "validacion" / "fase7_pestana_memoria.png"


def main():
    app = crear_aplicacion()
    p = proyecto_de_la_memoria()
    d = Documento(p)
    w = App(d)
    w.resize(1400, 850)
    w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    w.show()
    app.processEvents()
    d.poner_resultado(calculo.ejecutar(p))
    w.pestanas.setCurrentWidget(w.pestana_memoria)
    for _ in range(3):
        app.processEvents()
    w.grab().save(str(SALIDA))
    print("guardado:", SALIDA)
    w._preguntar = lambda *a, **k: True
    w.close()


if __name__ == "__main__":
    main()
