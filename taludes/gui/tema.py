"""Temas de color de la interfaz (claro y oscuro). Solo datos y un observador: no importa Qt.

El verde de la marca COTA CERO (#08FE75 y #05B957) es el acento en los dos temas. Las figuras de la memoria y
"Guardar imagen" se dibujan siempre con `CLARO` (papel), sea cual sea el tema de la pantalla.
"""

from __future__ import annotations

import weakref
from dataclasses import dataclass, fields

VERDE = "#08FE75"
VERDE_OSC = "#05B957"


@dataclass(frozen=True)
class Tema:
    nombre: str
    # --- interfaz
    ventana: str            # fondo de la ventana y de los paneles
    tarjeta: str            # fondo de tarjetas, grupos, menús y diálogos
    texto: str
    atenuado: str           # texto secundario (notas)
    borde: str
    borde_suave: str        # cuadrículas de tablas y divisores
    campo: str              # fondo de campos de edición, tablas y listas
    campo_deshab: str
    texto_deshab: str
    encabezado: str         # encabezado de tabla
    alterna: str            # fila alterna de las tablas
    celda_fija: str         # celdas no editables
    seleccion: str
    seleccion_texto: str
    pestana: str
    pestana_texto: str
    pestana_hover: str
    pestana_activa: str
    boton_hover: str
    boton_presionado: str
    menu_hover: str
    scroll: str
    scroll_hover: str
    divisor: str
    check_borde: str
    icono_flecha: str       # archivo de iconos/
    # --- dibujo
    lienzo: str
    cuadricula: str
    cuadricula_eje: str
    rotulo_eje: str         # números de los ejes
    texto_dibujo: str       # rótulos de estratos y del dibujo
    trazo: str              # superficie del terreno, vértices y contornos fuertes
    linea_contacto: str
    halo: str               # resaltado de la línea seleccionada
    vertice: str            # relleno de los vértices
    tarjeta_dibujo: str     # fondo de las etiquetas y de la leyenda sobre el dibujo
    agua: str
    carga: str
    bloque: str
    bloque_relleno: str
    arco: str
    masa: str
    circulo_tenue: str
    tangencia: str
    mapa_nulo: str
    # --- estados (texto, fondo, borde)
    cumple: tuple
    nocumple: tuple
    aviso: tuple
    info: tuple
    # --- tramas: tinta (color y opacidad) de los motivos sobre los estratos
    tinta_trama: str
    alfa_trama: float


CLARO = Tema(
    nombre="claro",
    ventana="#f4f4f4", tarjeta="#ffffff", texto="#1d1d1f", atenuado="#6b6b6b", borde="#d6d6d6",
    borde_suave="#e6e6e6", campo="#ffffff", campo_deshab="#f0f0f0", texto_deshab="#8c8c8c", encabezado="#f1f1f1",
    alterna="#fafafa", celda_fija="#ececec", seleccion="#d4fbe6", seleccion_texto="#111111",
    pestana="#e9e9e9", pestana_texto="#444444", pestana_hover="#e0e0e0", pestana_activa="#ffffff",
    boton_hover="#ecfff4", boton_presionado="#d2fbe4", menu_hover="#e6fdf0", scroll="#c6c6c6",
    scroll_hover="#ababab", divisor="#e4e4e4", check_borde="#999999", icono_flecha="flecha.svg",
    lienzo="#ffffff", cuadricula="#eeeeee", cuadricula_eje="#b5b5b5", rotulo_eje="#6e6e6e", texto_dibujo="#3a3a3a",
    trazo="#000000", linea_contacto="#4d4d4d", halo="#b9ffd9", vertice="#ffffff", tarjeta_dibujo="#ffffff",
    agua="#1f6fb2", carga="#b03a2e", bloque="#b9632a", bloque_relleno="#f6d5c0", arco="#b03a2e", masa="#e6a79f",
    circulo_tenue="#e3c2be", tangencia="#7a7a7a", mapa_nulo="#9b9b9b",
    cumple=("#145a32", "#e9f7ef", "#b6e3c8"), nocumple=("#922b21", "#fdecea", "#e6a9a1"),
    aviso=("#7e5109", "#fef5e7", "#ecd9a8"), info=("#444444", "#f4f4f4", "#dddddd"),
    tinta_trama="#000000", alfa_trama=0.35)

OSCURO = Tema(
    nombre="oscuro",
    ventana="#1e1e1e", tarjeta="#262626", texto="#e6e6e6", atenuado="#a3a3a3", borde="#3c3c3c",
    borde_suave="#333333", campo="#2d2d2d", campo_deshab="#242424", texto_deshab="#7d7d7d", encabezado="#2d2d2d",
    alterna="#2a2a2a", celda_fija="#333333", seleccion="#14573a", seleccion_texto="#ffffff",
    pestana="#2a2a2a", pestana_texto="#b8b8b8", pestana_hover="#333333", pestana_activa="#262626",
    boton_hover="#1c3a2b", boton_presionado="#14573a", menu_hover="#14573a", scroll="#4a4a4a",
    scroll_hover="#5f5f5f", divisor="#333333", check_borde="#8a8a8a", icono_flecha="flecha_claro.svg",
    lienzo="#262626", cuadricula="#303030", cuadricula_eje="#5a5a5a", rotulo_eje="#9a9a9a", texto_dibujo="#e6e6e6",
    trazo="#f0f0f0", linea_contacto="#b8b8b8", halo="#1f6b47", vertice="#262626", tarjeta_dibujo="#2d2d2d",
    agua="#5aa9e6", carga="#ff8f82", bloque="#e0905a", bloque_relleno="#4a3326", arco="#ff8f82", masa="#7a4a45",
    circulo_tenue="#6b4a46", tangencia="#9a9a9a", mapa_nulo="#7d7d7d",
    cumple=("#7be0a4", "#12301f", "#1f5a3a"), nocumple=("#ff9a8f", "#3a1a17", "#6b2f29"),
    aviso=("#f0c36d", "#34290f", "#5e4a17"), info=("#c8c8c8", "#2d2d2d", "#444444"),
    tinta_trama="#ffffff", alfa_trama=0.30)

TEMAS = {"claro": CLARO, "oscuro": OSCURO}

_actual: Tema = CLARO
_observadores: list = []          # referencias débiles a las funciones que reaccionan al cambio


def actual() -> Tema:
    return _actual


def poner(nombre: str) -> Tema:
    """Activa un tema por nombre ("claro" u "oscuro"; otro valor deja el claro) y avisa a los observadores."""
    global _actual
    nuevo = TEMAS.get(nombre, CLARO)
    cambio = nuevo is not _actual
    _actual = nuevo
    if cambio:
        _notificar()
    return _actual


def suscribir(fn) -> None:
    """Registra `fn()` (función o método) para llamarla al cambiar el tema; la referencia es débil."""
    try:
        ref = weakref.WeakMethod(fn)
    except TypeError:
        ref = weakref.ref(fn)
    _observadores.append(ref)


def _notificar() -> None:
    vivos = []
    for ref in list(_observadores):
        fn = ref()
        if fn is None:
            continue
        vivos.append(ref)
        try:
            fn()
        except RuntimeError:        # el objeto de Qt ya fue destruido
            pass
    _observadores[:] = vivos


def atributos() -> tuple[str, ...]:
    return tuple(f.name for f in fields(Tema))


def _luminancia(color: str) -> float:
    c = color.lstrip("#")
    canales = []
    for i in (0, 2, 4):
        v = int(c[i:i + 2], 16) / 255
        canales.append(v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4)
    return 0.2126 * canales[0] + 0.7152 * canales[1] + 0.0722 * canales[2]


def contraste(a: str, b: str) -> float:
    """Relación de contraste WCAG entre dos colores #rrggbb."""
    la, lb = _luminancia(a), _luminancia(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)
