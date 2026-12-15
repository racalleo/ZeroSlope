"""Capturas de la interfaz de una sola área de trabajo -> docs/validacion/interfaz_*.png.

Los tres modos en claro (1400 x 850 y 1100 x 680), dos en oscuro y cada ventana de definición y de resultados.
Perfil de empresa ficticio; nunca se lee ni se escribe la configuración real.
Qt real con WA_DontShowOnScreen y grab(): nunca QT_QPA_PLATFORM=offscreen.
Uso: python docs/fuentes/captura_interfaz.py
"""

import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import app_captura as ac  # noqa: E402


SALIDA = ac.RAIZ / "docs" / "validacion"
TAMANOS = ((1400, 850), (1100, 680))


def modos(app, w, sufijo: str):
    w.lienzo_modelo.seleccionar(ref=("superficie",), punto=1)
    w.panel_modelo.tabla_puntos.selectRow(1)
    ac.foto(app, w, SALIDA / f"interfaz_modelo_{sufijo}.png", modo="modelo")
    ac.foto(app, w, SALIDA / f"interfaz_analisis_{sufijo}.png", modo="analisis")
    ac.foto(app, w, SALIDA / f"interfaz_resultados_{sufijo}.png", modo="resultados", vista="circulo",
            condicion="pseudoestatico")
    ac.foto(app, w, SALIDA / f"interfaz_mapa_{sufijo}.png", modo="resultados", vista="mapa", condicion="estatico")


def ventanas(app, w, sufijo: str):
    def f(nombre, dialogo, antes=None):
        ac.foto_ventana(app, w, dialogo, SALIDA / f"interfaz_ventana_{nombre}_{sufijo}.png", antes)

    f("datos", w.dialogo_proyecto)
    f("materiales", w.dialogo_materiales, lambda d: d.seleccionar(0))
    material = w.dialogo_materiales.dialogo_material
    material.preparar(0)
    f("material", material)
    f("estratos", w.dialogo_estratos)
    f("sismo", w.dialogo_sismo)
    f("cargas", w.dialogo_cargas, lambda d: d.seleccionar(("distribuida", 0)))
    f("modelo", w.dialogo_modelo)
    w.poner_modo("resultados")
    f("resumen", w.panel_resultados.ventana_resumen)
    f("dovelas", w.panel_resultados.ventana_dovelas)
    ac.completar_memoria(w)
    w.documento.poner_resultado(RESULTADO[0])
    for i, nombre in enumerate(("memoria_empresa", "memoria_documento", "memoria_textos", "memoria_contenido")):
        f(nombre, w.dialogo_memoria, lambda d, k=i: d.elegir(k))


RESULTADO: list = []


def main():
    for ancho, alto in TAMANOS:
        app, w = ac.preparar("claro", ancho, alto)
        sufijo = f"claro_{ancho}"
        modos(app, w, sufijo)
        if ancho == 1400:
            RESULTADO[:] = [w.documento.resultado]
            ventanas(app, w, "claro")
        ac.cerrar(app, w)
    app, w = ac.preparar("oscuro", 1100, 680)
    modos(app, w, "oscuro_1100")
    ac.foto_ventana(app, w, w.dialogo_materiales, SALIDA / "interfaz_ventana_materiales_oscuro.png",
                    lambda d: d.seleccionar(0))
    ac.cerrar(app, w)


if __name__ == "__main__":
    main()
