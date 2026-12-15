"""Ayuda común de los scripts de captura: la ventana con el ejemplo calculado, sin tocar la configuración del usuario.

Qt real con WA_DontShowOnScreen y grab(): nunca QT_QPA_PLATFORM=offscreen.
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from PySide6.QtCore import Qt  # noqa: E402

from taludes import calculo, configuracion, perfil  # noqa: E402
from taludes.documento import Documento  # noqa: E402
from taludes.gui import estilo, tema  # noqa: E402
from taludes.gui.app import App, crear_aplicacion  # noqa: E402
from taludes.proyecto import proyecto_ejemplo  # noqa: E402


def proyecto_de_captura():
    p = proyecto_ejemplo()
    p.datos.update({"proyecto": "Talud de ejemplo", "ubicacion": "Quito, Ecuador", "cliente": "Cliente de ejemplo",
                    "calculista": "Nombre Apellido", "fecha": "10/12/2026"})
    p.agregar_carga_distribuida(1.0, 9.0, 5.0)
    p.poner_sismo_dato("zona", "V")
    p.poner_sismo_dato("perfil", "D")
    return p


def perfil_de_captura() -> Path:
    """Carpeta temporal con el perfil de empresa FICTICIO; el perfil real del usuario no se lee ni se escribe."""
    import memoria_ejemplo as me
    trabajo = Path(tempfile.mkdtemp(prefix="captura_perfil_"))
    carpeta = trabajo / "perfil"
    perfil.importar_logo(me.logo_monograma(trabajo / "logo_origen.png"), carpeta)
    perfil.guardar(me.perfil_ficticio(), carpeta)
    perfil.carpeta_defecto = lambda: carpeta                # solo en este proceso de captura
    return carpeta


def completar_memoria(w) -> None:
    """Rellena con datos ficticios la memoria del documento de la ventana (logo del cliente, adjunto, textos)."""
    import memoria_ejemplo as me
    trabajo = Path(tempfile.mkdtemp(prefix="captura_memoria_"))
    cliente = me.imagen_cliente(trabajo / "cliente.png").read_bytes()
    croquis = me.croquis_adjunto(trabajo / "croquis.png")

    def aplicar(p):
        p.poner_logo_cliente(cliente)
        p.agregar_adjunto(croquis, "Croquis de ubicación del talud (ficticio)")
        p.poner_revisiones([
            {"rev": "0", "fecha": "01/12/2026", "elaboro": "Nombre Apellido", "descripcion": "Emisión para revisión"},
            {"rev": "1", "fecha": "11/12/2026", "elaboro": "Nombre Apellido", "descripcion": "Incorpora la sobrecarga"}])
        p.poner_memoria_texto("observaciones", "Los resultados corresponden a los parámetros de ejemplo.")
        for k, v in (("codigo", "P-001"), ("numero_memoria", "MC-001"), ("revision", "1"), ("plano", "E-101"),
                     ("titulo_calculista", "Ing. Civil"), ("registro", "Reg. 0000"), ("revisor", "Nombre Apellido")):
            p.poner_dato(k, v)
    w.documento.editar("Datos de captura", aplicar)
    w.documento.modificado = False


def preparar(nombre_tema: str = "claro", ancho: int = 1400, alto: int = 850, calculado: bool = True):
    """Devuelve (app, ventana). La configuración del usuario no se lee ni se escribe en este proceso."""
    temporal = Path(tempfile.mkdtemp(prefix="captura_config_")) / "configuracion.json"
    configuracion.ruta_defecto = lambda: temporal
    app = crear_aplicacion()
    perfil_de_captura()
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
        w.panel_analisis._mostrar_estado("Cálculo terminado.", "ok")
    return app, w


def foto(app, w, destino: Path, modo=None, vista=None, condicion=None, widget=None):
    """Guarda una captura de la ventana (o de `widget`) en el modo ("modelo", "analisis", "resultados"), la vista de
    resultados ("circulo" o "mapa") y la condición pedidos."""
    r = w.panel_resultados
    if modo is not None:
        w.poner_modo(modo)
    if vista is not None:
        r.ver(vista)
    if condicion is not None:
        r.combo_condicion.setCurrentIndex(r.combo_condicion.findData(condicion))
        r._cambio_seleccion()
    w.statusBar().clearMessage()
    for _ in range(4):
        app.processEvents()
    (widget or w).grab().save(str(destino))
    print("guardado:", destino)


def foto_ventana(app, w, dialogo, destino: Path, antes=None, ancho: int | None = None, alto: int | None = None):
    """Captura una ventana de definición o de resultados sin mostrarla en pantalla; la cierra sin guardar cambios."""
    dialogo.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    dialogo.show()
    if ancho:
        dialogo.resize(ancho, alto)
    if antes is not None:
        antes(dialogo)
    foto(app, w, destino, widget=dialogo)
    getattr(dialogo, "reject", dialogo.hide)()


def cerrar(app, w):
    w._preguntar = lambda *a, **k: True
    w.close()
