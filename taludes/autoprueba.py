r"""Autoprueba del programa (sin ventanas visibles): comprueba que el cálculo, el archivo y la memoria funcionan.

Uso:  python main.py --autoprueba <carpeta>   (o ZeroSlope.exe --autoprueba <carpeta> en el programa instalado)
Escribe <carpeta>/autoprueba.txt con el resultado de cada paso y devuelve código de salida 0 si todo salió bien.

El paso 2 compara el cálculo con una referencia publicada (ACADS 1(c), Slide2: FS de Bishop 1.405, Janbu corregido
1.357, Spencer 1.375 y Morgenstern-Price 1.374), de modo que quien
instala el programa verifica el cálculo en su propia máquina.
"""
from __future__ import annotations

import math
import os
import tempfile
import time
import traceback
from datetime import datetime
from typing import Callable, NamedTuple

from . import calculo, memoria, rutas, version
from .perfil import PerfilEmpresa
from .proyecto import MaterialDatos, Proyecto, proyecto_ejemplo

# ACADS 1(c) (Rocscience, RS2 Slope Stability Verification Manual, Part 1, problema #3). kN, kPa, kN/m3, m.
# Los mismos datos que tests/casos_geometria.py (una prueba comprueba que no se separen).
ACADS_1C_FS_SLIDE2 = 1.405
ACADS_1C_TOLERANCIA = 0.03
# Slide2, mismo problema (tabla del manual): Janbu corregido, Spencer y GLE/Morgenstern-Price
ACADS_1C_FS_RIGUROSOS = {"janbu": 1.357, "spencer": 1.375, "mp": 1.374}


class ResultadoPaso(NamedTuple):
    nombre: str
    ok: bool
    detalle: str
    segundos: float


def proyecto_acads_1c() -> Proyecto:
    """ACADS 1(c) con la norma Personalizada (kh = 0 y FS mínimos arbitrarios, que no cambian el FS)."""
    p = Proyecto(
        superficie=[[20, 25], [30, 25], [50, 35], [70, 35]],
        contactos=[[[20, 25], [30, 25], [40, 27], [50, 29], [54, 31], [70, 31]],
                   [[20, 25], [30, 25], [40, 27], [52, 24], [70, 24]]],
        y_fondo=20.0, gamma_w=9.81,
        materiales=[MaterialDatos("suelo 1", 19.5, 19.5, 0.0, 38.0), MaterialDatos("suelo 2", 19.5, 19.5, 5.3, 23.0),
                    MaterialDatos("suelo 3", 19.5, 19.5, 7.2, 20.0)],
        asignacion=[0, 1, 2])
    p.poner_norma("Personalizada")
    p.poner_sismo_dato("kh", 0.0)
    p.poner_sismo_dato("fs_estatico", 1.5)
    p.poner_sismo_dato("fs_pseudo", 1.0)
    return p


def proyecto_de_la_prueba() -> Proyecto:
    """Proyecto de ejemplo del programa con la zona V y el perfil D (como la memoria de ejemplo)."""
    p = proyecto_ejemplo()
    p.poner_sismo_dato("zona", "V")
    p.poner_sismo_dato("perfil", "D")
    return p


def _fs_de(res) -> list:
    return [v.fs for c in (res.estatico, res.pseudoestatico) for v in c.verificaciones.values()]


def ejecutar(carpeta: str | None = None, extra: dict | None = None) -> list[ResultadoPaso]:
    """Ejecuta los pasos, escribe `autoprueba.txt` en `carpeta` y devuelve el resultado de cada paso.

    Cada paso va aislado: si lanza, se registra como FALLA con la última línea del error y los demás siguen.
    `extra`: pasos adicionales {nombre: función} (para pruebas).
    """
    carpeta = carpeta or os.path.join(tempfile.gettempdir(), "ZeroSlope_autoprueba")
    os.makedirs(carpeta, exist_ok=True)
    pasos: list[ResultadoPaso] = []
    ctx: dict = {}

    def paso(nombre: str, fn: Callable[[], object]) -> None:
        t0 = time.perf_counter()
        try:
            ok, detalle = True, str(fn() or "")
        except Exception:  # noqa: BLE001 - se informa cualquier falla en el reporte
            ok, detalle = False, traceback.format_exc(limit=3).strip().splitlines()[-1]
        pasos.append(ResultadoPaso(nombre, ok, detalle, time.perf_counter() - t0))

    def necesita(clave: str, de: str):
        if clave not in ctx:
            raise RuntimeError(f"depende del paso '{de}', que falló")
        return ctx[clave]

    def calcular():
        p = proyecto_de_la_prueba()
        res = calculo.ejecutar(p)
        if res.cancelado:
            raise RuntimeError("el cálculo se canceló")
        fs = _fs_de(res)
        if not all(f is not None and math.isfinite(f) and f > 0 for f in fs):
            raise RuntimeError(f"algún FS no es finito: {fs}")
        ctx["p"], ctx["res"] = p, res
        return "FS %s estático %.3f, pseudo-estático %.3f" % (res.nombres_metodos[0][1], fs[0],
                                                              fs[len(res.metodos)])

    def referencia():
        p = proyecto_acads_1c()
        p.poner_analisis(metodos=["bishop", "janbu", "spencer", "mp"])
        res = calculo.ejecutar(p)
        refs = {"bishop": ACADS_1C_FS_SLIDE2, **ACADS_1C_FS_RIGUROSOS}
        partes = []
        for metodo, ref in refs.items():
            fs = res.estatico.critico(metodo).resultado(metodo).fs
            if fs is None:
                raise RuntimeError(f"ACADS 1(c): {metodo} no dio solución")
            dif = (fs - ref) / ref
            if abs(dif) > ACADS_1C_TOLERANCIA:
                raise RuntimeError(f"ACADS 1(c): FS de {dict(res.estatico.nombres_metodos)[metodo]} {fs:.3f} frente a "
                                   f"{ref} de Slide2 ({dif * 100:+.2f} %, límite {ACADS_1C_TOLERANCIA * 100:g} %)")
            partes.append(f"{metodo} {fs:.3f} ({dif * 100:+.2f} %)")
        return "ACADS 1(c) frente a Slide2: " + ", ".join(partes)

    def archivo():
        p = proyecto_de_la_prueba()
        ruta = os.path.join(carpeta, "autoprueba" + version.EXTENSION)
        p.guardar(ruta)
        q = Proyecto.abrir(ruta)
        if q.a_dict() != p.a_dict():
            raise RuntimeError("el proyecto reabierto no es igual al guardado")
        return os.path.basename(ruta)

    def figuras():
        from PySide6.QtWidgets import QApplication

        from .gui import figuras as fig
        from .gui.app import crear_aplicacion
        if QApplication.instance() is None:
            crear_aplicacion()
        p, res = necesita("p", "cálculo del ejemplo"), necesita("res", "cálculo del ejemplo")
        destino = os.path.join(carpeta, "figuras")
        figs = fig.generar_figuras(p, res, destino, memoria.OpcionesMemoria("completo"))
        faltan = [k for k, r in figs.items() if not os.path.isfile(r) or os.path.getsize(r) == 0]
        if not figs or faltan:
            raise RuntimeError(f"figuras vacías o ausentes: {faltan or 'ninguna generada'}")
        ctx["figs"] = figs
        return f"{len(figs)} PNG"

    def pdf():
        p, res = necesita("p", "cálculo del ejemplo"), necesita("res", "cálculo del ejemplo")
        figs = necesita("figs", "figuras de la memoria")
        if memoria.buscar_tectonic() is None:
            raise FileNotFoundError("no se encontró Tectonic (motor LaTeX): la memoria PDF no se puede generar")
        ruta = os.path.join(carpeta, "Memoria_autoprueba.pdf")
        # perfil por omisión inyectado (en una carpeta de la autoprueba): nunca toca el perfil real del usuario
        r = memoria.generar(p, res, ruta, figs, memoria.OpcionesMemoria("completo"), perfil=PerfilEmpresa(),
                            carpeta_perfil=os.path.join(carpeta, "perfil_autoprueba"))
        if not r.pdf or not os.path.isfile(r.pdf) or os.path.getsize(r.pdf) < 1000:
            raise RuntimeError("el PDF de la memoria no se generó")
        return os.path.basename(r.pdf)

    def ayuda_pdf():
        from . import ayuda
        faltan = [n for _t, n in ayuda.DOCUMENTOS if not (ayuda.carpeta() / n).is_file()]
        if faltan:
            raise FileNotFoundError(f"faltan documentos de ayuda en {ayuda.carpeta()}: {', '.join(faltan)}")
        return f"{len(ayuda.DOCUMENTOS)} PDF"

    paso("cálculo del ejemplo", calcular)
    paso("comprobación frente a referencia (ACADS 1(c))", referencia)
    paso("guardar y reabrir el proyecto", archivo)
    paso("figuras de la memoria", figuras)
    paso("memoria PDF", pdf)
    paso("documentos de ayuda (manual incluido)", ayuda_pdf)
    for nombre, fn in (extra or {}).items():
        paso(nombre, fn)

    with open(os.path.join(carpeta, "autoprueba.txt"), "w", encoding="utf-8") as fh:
        fh.write(f"{version.PROGRAMA} {version.VERSION} - autoprueba {datetime.now():%d/%m/%Y %H:%M}\n")
        fh.write(f"Programa instalado: {'sí' if rutas.empaquetado() else 'no (desarrollo)'}\n")
        fh.write(f"Tectonic: {memoria.buscar_tectonic()}\n")
        fh.write(f"Caché LaTeX: {memoria.entorno_tectonic().get('TECTONIC_CACHE_DIR', '(la de Tectonic)')}\n\n")
        for r in pasos:
            fh.write(f"{'OK   ' if r.ok else 'FALLA'} {r.nombre} ({r.segundos:.1f} s) - {r.detalle}\n")
        fh.write("\nResultado: " + ("TODO OK" if all(r.ok for r in pasos) else "HAY FALLAS") + "\n")
    return pasos
