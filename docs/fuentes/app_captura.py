"""Ayuda común de los scripts de captura: la ventana con el ejemplo calculado, sin tocar la configuración del usuario.

Qt real con WA_DontShowOnScreen y grab(): nunca QT_QPA_PLATFORM=offscreen.
"""

from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from PySide6.QtCore import Qt  # noqa: E402

from taludes import calculo  # noqa: E402
from taludes.documento import Documento  # noqa: E402
from taludes.gui import estilo, tema  # noqa: E402
from taludes.gui.app import App, crear_aplicacion  # noqa: E402
from taludes.proyecto import proyecto_ejemplo  # noqa: E402


def proyecto_de_captura():
    p = proyecto_ejemplo()
    p.datos.update({"proyecto": "Talud de ejemplo", "ubicacion": "Quito, Ecuador", "cliente": "Cliente de ejemplo",
                    "calculista": "Ing. Responsable", "fecha": "10/12/2026"})
    p.agregar_carga_distribuida(1.0, 9.0, 5.0)
    p.poner_sismo_dato("zona", "V")
    p.poner_sismo_dato("perfil", "D")
    return p


def preparar(nombre_tema: str = "claro", ancho: int = 1400, alto: int = 850, calculado: bool = True):
    """Devuelve (app, ventana). El tema se activa sin guardarlo en la configuración del usuario."""
    app = crear_aplicacion()
    t = tema.poner(nombre_tema)
    estilo.aplicar_tema(app, t)
    p = proyecto_de_captura()
    resultado = calculo.ejecutar(p) if calculado else None
    d = Documento(p)
    w = App(d)
    w.resize(ancho, alto)
    w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    w.show()
    app.processEvents()
    if resultado is not None:
        d.poner_resultado(resultado)
        w.pestana_analisis._mostrar_estado("Cálculo terminado.", "ok")
    return app, w


def foto(app, w, destino: Path, pestana=None, subpestana=None, condicion=None, widget=None):
    """Guarda una captura de la ventana (o de `widget`) con la pestaña y subpestaña pedidas."""
    r = w.pestana_resultados
    if pestana is not None:
        w.pestanas.setCurrentWidget(pestana)
    if subpestana is not None:
        r.subpestanas.setCurrentIndex(subpestana)
    if condicion is not None:
        r.combo_condicion.setCurrentIndex(r.combo_condicion.findData(condicion))
        r._cambio_seleccion()
    for _ in range(4):
        app.processEvents()
    (widget or w).grab().save(str(destino))
    print("guardado:", destino)


def cerrar(app, w):
    w._preguntar = lambda *a, **k: True
    w.close()
