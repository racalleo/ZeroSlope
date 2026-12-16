"""Figuras de la memoria de cálculo: PNG generados con los mismos lienzos de la interfaz, fuera de pantalla.

Cada lienzo se crea con tamaño fijo (1100 x 600), se dibuja y se exporta con `Lienzo.exportar_png` con el tema
claro (la memoria ya lleva el logo en cada página). Debe llamarse desde el hilo de la interfaz.
"""

from __future__ import annotations

import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from ..calculo import CONDICIONES, METODOS, ResultadoCalculo
from ..documento import Documento
from ..formato import estado_texto, fs_texto, num
from ..memoria import OpcionesMemoria
from ..proyecto import Proyecto
from .lienzo_resultados import LienzoCirculoCritico, LienzoMapaFS
from .lienzo_talud import LienzoModelo
from .tema import CLARO

ANCHO, ALTO = 1100, 600          # tamaño lógico del lienzo (px)
ESCALA = 2.0                     # el PNG sale de ANCHO * ESCALA x ALTO * ESCALA
ESCALA_TEXTO = 1.7               # agranda etiquetas, leyenda, cotas y ejes para que se lean a todo el ancho de la columna
NOMBRE_CONDICION = dict(CONDICIONES)
NOMBRE_METODO = dict(METODOS)


def _preparar(lienzo):
    lienzo.tema_fijo = CLARO                    # la memoria es papel: siempre tema claro
    lienzo.escala_texto = ESCALA_TEXTO
    lienzo.reservar_leyenda = True
    lienzo.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    lienzo.setFixedSize(ANCHO, ALTO)
    lienzo.show()
    QApplication.processEvents()
    lienzo.ajustar_vista(redibujar=False)
    return lienzo


def _leyenda_critico(cond, cond_clave: str, met_clave: str) -> tuple[str, str]:
    v = cond.verificacion(met_clave)
    crit = cond.critico(met_clave)
    texto = (f"{NOMBRE_METODO[met_clave]} - {NOMBRE_CONDICION[cond_clave]}\n"
             f"FS = {fs_texto(v.fs)}   (mínimo {num(v.minimo, 2)})   {estado_texto(v.estado)}")
    if crit is not None:
        c = crit.circulo
        texto += f"\ncentro ({num(c.xc, 2)}; {num(c.yc, 2)})   R = {num(c.R, 2)} m"
    else:
        texto += "\nsin círculo crítico"
    return texto, v.estado


def generar_figuras(proyecto: Proyecto, resultado: ResultadoCalculo, carpeta: str,
                    opciones: OpcionesMemoria | None = None) -> dict[str, str]:
    """Crea en `carpeta` los PNG de la memoria y devuelve {clave: ruta}.

    Claves: "modelo", "critico_<condicion>_<metodo>" (4) y, en modo búsqueda y si `opciones.incluir_mapa`,
    "mapa_<condicion>_<metodo>" (4). Los lienzos trabajan sobre una copia del proyecto con el resultado dado: no
    tocan el documento del usuario ni recalculan nada.
    """
    if QApplication.instance() is None:
        raise RuntimeError("No hay aplicación Qt: las figuras se generan desde la interfaz.")
    opciones = opciones or OpcionesMemoria()
    os.makedirs(carpeta, exist_ok=True)
    doc = Documento(proyecto.copia())
    doc.poner_resultado(resultado)
    figs: dict[str, str] = {}
    lienzos = []

    def exportar(lienzo, clave: str) -> None:
        ruta = os.path.join(carpeta, clave + ".png")
        lienzo.exportar_png(ruta, ESCALA)
        figs[clave] = ruta

    try:
        modelo = _preparar(LienzoModelo(doc))
        lienzos.append(modelo)
        exportar(modelo, "modelo")
        circulo = _preparar(LienzoCirculoCritico(doc))
        lienzos.append(circulo)
        for cond_clave, _ in CONDICIONES:
            cond = resultado.condicion_de(cond_clave)
            for met_clave, _ in cond.nombres_metodos:
                texto, estado = _leyenda_critico(cond, cond_clave, met_clave)
                circulo.mostrar(cond.critico(met_clave), texto, estado)
                exportar(circulo, f"critico_{cond_clave}_{met_clave}")
        if resultado.modo == "busqueda" and opciones.incluir_mapa:
            mapa = _preparar(LienzoMapaFS(doc))
            lienzos.append(mapa)
            for cond_clave, _ in CONDICIONES:
                cond = resultado.condicion_de(cond_clave)
                if cond.busqueda is None:
                    continue
                for met_clave, met_nombre in cond.nombres_metodos:
                    mapa.mostrar(cond.busqueda.mapa, met_clave,
                                 f"Mapa de FS - {met_nombre} - {NOMBRE_CONDICION[cond_clave]}")
                    exportar(mapa, f"mapa_{cond_clave}_{met_clave}")
    finally:
        for lienzo in lienzos:
            lienzo.close()
            lienzo.deleteLater()
        QApplication.processEvents()
    return figs
