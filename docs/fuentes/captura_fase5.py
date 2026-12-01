"""Capturas de la interfaz de la fase 5 (ejemplo cargado, ventana de 1400 x 850) en docs/validacion/.

Qt real con WA_DontShowOnScreen y grab(): nunca QT_QPA_PLATFORM=offscreen.
Uso: python docs/fuentes/captura_fase5.py
"""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from PySide6.QtCore import Qt  # noqa: E402

from taludes.documento import Documento  # noqa: E402
from taludes.gui.app import App, crear_aplicacion  # noqa: E402
from taludes.proyecto import proyecto_ejemplo  # noqa: E402

SALIDA = RAIZ / "docs" / "validacion"


def main():
    app = crear_aplicacion()
    p = proyecto_ejemplo()
    p.datos.update({"proyecto": "Talud de ejemplo", "ubicacion": "Quito, Ecuador", "cliente": "Cliente de ejemplo",
                    "calculista": "Ing. Responsable", "fecha": "30/11/2026",
                    "notas": "Corte de 10 m en relleno sobre arcilla, con nivel freático a media altura."})
    p.agregar_carga_distribuida(1.0, 9.0, 5.0)
    w = App(Documento(p))
    w.resize(1400, 850)
    w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    w.show()
    app.processEvents()
    for pestana, nombre in ((w.pestana_geometria, "fase5_geometria.png"),
                            (w.pestana_materiales, "fase5_materiales.png")):
        w.pestanas.setCurrentWidget(pestana)
        app.processEvents()
        if pestana is w.pestana_geometria:
            w.pestana_geometria.lienzo.seleccionar(ref=("superficie",), punto=1)
            w.pestana_geometria.tabla_puntos.selectRow(1)
        if pestana is w.pestana_materiales:
            w.pestana_materiales.lienzo.seleccionar_estrato(0)
        app.processEvents()
        destino = SALIDA / nombre
        w.grab().save(str(destino))
        print("guardado:", destino)
    # Proyecto ya no es pestaña: es el diálogo "Datos del proyecto" (se captura sin abrirlo de forma modal)
    dlg = w.dialogo_proyecto
    dlg.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    dlg.show()
    app.processEvents()
    destino = SALIDA / "ajustes_dialogo_proyecto.png"
    dlg.grab().save(str(destino))
    print("guardado:", destino)
    dlg.close()
    w._preguntar = lambda *a, **k: True
    w.close()


if __name__ == "__main__":
    main()
