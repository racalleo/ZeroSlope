"""Capturas de la interfaz de la fase 6 (ejemplo ya calculado, ventana de 1400 x 850) en docs/validacion/.

Qt real con WA_DontShowOnScreen y grab(): nunca QT_QPA_PLATFORM=offscreen.
Uso: python docs/fuentes/captura_fase6.py
"""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from PySide6.QtCore import Qt  # noqa: E402

from taludes import calculo  # noqa: E402
from taludes.documento import Documento  # noqa: E402
from taludes.gui.app import App, crear_aplicacion  # noqa: E402
from taludes.proyecto import proyecto_ejemplo  # noqa: E402

SALIDA = RAIZ / "docs" / "validacion"


def main():
    app = crear_aplicacion()
    p = proyecto_ejemplo()
    p.datos.update({"proyecto": "Talud de ejemplo", "ubicacion": "Quito, Ecuador", "calculista": "Ing. Responsable"})
    p.agregar_carga_distribuida(1.0, 9.0, 5.0)
    p.poner_sismo_dato("zona", "V")                         # NEC: zona V, perfil D (valores cualquiera válidos)
    p.poner_sismo_dato("perfil", "D")
    resultado = calculo.ejecutar(p)
    d = Documento(p)
    w = App(d)
    w.resize(1400, 850)
    w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    w.show()
    app.processEvents()
    d.poner_resultado(resultado)
    w.pestana_analisis._mostrar_estado("Cálculo terminado.", "ok")
    r = w.pestana_resultados

    def foto(pestana, nombre, subpestana=None, condicion=None):
        w.pestanas.setCurrentWidget(pestana)
        if subpestana is not None:
            r.subpestanas.setCurrentIndex(subpestana)
        if condicion is not None:
            r.combo_condicion.setCurrentIndex(r.combo_condicion.findData(condicion))
            r._cambio_seleccion()
        for _ in range(3):
            app.processEvents()
        destino = SALIDA / nombre
        w.grab().save(str(destino))
        print("guardado:", destino)

    foto(w.pestana_sismo, "fase6_sismo.png")
    foto(w.pestana_analisis, "fase6_analisis.png")
    foto(r, "fase6_resumen.png", 0)
    foto(r, "fase6_circulo.png", 1, "pseudoestatico")
    foto(r, "fase6_dovelas.png", 2)
    foto(r, "fase6_mapa.png", r.indice_mapa, "estatico")
    w._preguntar = lambda *a, **k: True
    w.close()


if __name__ == "__main__":
    main()
