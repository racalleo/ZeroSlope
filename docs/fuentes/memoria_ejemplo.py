"""Genera docs/Memoria_ejemplo.pdf (y docs/Memoria_ejemplo_archivos/) con el proyecto de ejemplo calculado.

Usa un perfil de empresa FICTICIO ("Estudio Geotécnico Ejemplo S.A.", logo monograma, acento Grafito, pie con
variables), un logo de cliente, un adjunto y textos propios, para mostrar la memoria adaptable. El perfil vive en una
carpeta temporal: NUNCA toca el perfil real del usuario (%LOCALAPPDATA%\\ZeroSlope\\perfil).

NEC (zona V, perfil D), nivel completo. Necesita Tectonic. Qt real (figuras), nunca QT_QPA_PLATFORM=offscreen.
Uso: python docs/fuentes/memoria_ejemplo.py [--papel A4|Carta]   (por omisión Carta)
"""

import shutil
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from taludes import calculo, memoria, perfil  # noqa: E402
from taludes.gui import figuras  # noqa: E402
from taludes.gui.app import crear_aplicacion  # noqa: E402
from taludes.proyecto import proyecto_ejemplo  # noqa: E402


def _fuente(tam: int, negrita: bool = True):
    for nombre in ("arialbd.ttf" if negrita else "arial.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(nombre, tam)
        except OSError:
            continue
    return ImageFont.load_default()


def logo_monograma(ruta: Path, iniciales: str = "EG", color=(58, 63, 68)) -> Path:
    """Logo ficticio: monograma blanco sobre un cuadrado redondeado, con el nombre al lado (PNG con alfa)."""
    im = Image.new("RGBA", (900, 260), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((10, 10, 250, 250), radius=40, fill=color + (255,))
    f = _fuente(130)
    caja = d.textbbox((0, 0), iniciales, font=f)
    d.text((130 - (caja[0] + caja[2]) / 2, 130 - (caja[1] + caja[3]) / 2), iniciales, font=f, fill=(255, 255, 255, 255))
    d.text((290, 60), "ESTUDIO", font=_fuente(70), fill=color + (255,))
    d.text((290, 140), "GEOTÉCNICO", font=_fuente(70), fill=color + (255,))
    im.save(ruta)
    return ruta


def imagen_cliente(ruta: Path) -> Path:
    im = Image.new("RGBA", (500, 250), (255, 255, 255, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((10, 25, 200, 215), outline=(90, 90, 90, 255), width=14)
    d.text((225, 85), "CLIENTE", font=_fuente(58), fill=(90, 90, 90, 255))
    d.text((225, 150), "DE EJEMPLO", font=_fuente(40, False), fill=(90, 90, 90, 255))
    im.save(ruta)
    return ruta


def croquis_adjunto(ruta: Path) -> bytes:
    """Croquis ficticio de ubicación (adjunto de ejemplo)."""
    im = Image.new("RGB", (1200, 700), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.rectangle((30, 30, 1170, 670), outline=(60, 60, 60), width=3)
    d.polygon([(150, 560), (480, 300), (760, 330), (1050, 520), (1050, 600), (150, 600)], fill=(222, 214, 196),
              outline=(60, 60, 60))
    d.line([(520, 120), (520, 570)], fill=(139, 46, 46), width=5)
    d.text((540, 120), "Sección analizada (A-A)", font=_fuente(36), fill=(139, 46, 46))
    d.text((60, 50), "Croquis de ubicación del talud (dato ficticio)", font=_fuente(40), fill=(40, 40, 40))
    d.text((60, 620), "Norte", font=_fuente(30, False), fill=(40, 40, 40))
    ruta_png = ruta
    im.save(ruta_png)
    return ruta_png.read_bytes()


def proyecto_de_la_memoria():
    p = proyecto_ejemplo()
    p.datos.update({"proyecto": "Talud de ejemplo", "ubicacion": "Quito, Ecuador", "cliente": "Cliente de ejemplo",
                    "calculista": "Nombre Apellido", "titulo_calculista": "Ing. Civil", "codigo": "P-001",
                    "numero_memoria": "MC-001", "revision": "1", "plano": "E-101", "revisor": "Nombre Apellido",
                    "registro": "Reg. 0000", "fecha": "11/12/2026",
                    "notas": "Memoria de ejemplo generada con datos ficticios."})
    p.agregar_carga_distribuida(1.0, 9.0, 5.0)
    p.poner_analisis(metodos=["bishop", "fellenius", "janbu", "spencer", "mp"])
    p.poner_sismo_dato("zona", "V")
    p.poner_sismo_dato("perfil", "D")
    return p


def perfil_ficticio() -> perfil.PerfilEmpresa:
    return perfil.PerfilEmpresa(
        nombre="Estudio Geotécnico Ejemplo S.A.", direccion="Av. Ejemplo 123 y Calle Falsa, Quito",
        telefono="+593 2 000 0000", correo="contacto@ejemplo.test", web="www.ejemplo.test", color_acento="#3A3F44",
        pie="{empresa} - {proyecto} - {fecha}", mostrar_zeroslope=True, papel="A4")


def main():
    papel = "A4" if "--papel" in sys.argv and sys.argv[sys.argv.index("--papel") + 1].upper() == "A4" else "Carta"
    crear_aplicacion()
    trabajo = Path(tempfile.mkdtemp(prefix="memoria_ejemplo_trabajo_"))
    carpeta_perfil = trabajo / "perfil"                       # perfil FICTICIO: no es el del usuario
    perfil.importar_logo(logo_monograma(trabajo / "logo_origen.png"), carpeta_perfil)
    pf = perfil_ficticio()
    pf.papel = papel
    perfil.guardar(pf, carpeta_perfil)

    p = proyecto_de_la_memoria()
    p.poner_logo_cliente(imagen_cliente(trabajo / "cliente.png").read_bytes())
    p.agregar_adjunto(croquis_adjunto(trabajo / "croquis.png"), "Croquis de ubicación del talud (ficticio)")
    p.poner_revisiones([
        {"rev": "0", "fecha": "01/12/2026", "elaboro": "Nombre Apellido", "descripcion": "Emisión para revisión"},
        {"rev": "1", "fecha": "11/12/2026", "elaboro": "Nombre Apellido", "descripcion": "Incorpora la sobrecarga"}])
    p.poner_memoria_texto("alcance", memoria.alcance_base(p) + "\n\nLa memoria cubre la sección A-A del croquis "
                          "adjunto:\n- verificación estática y pseudo-estática;\n- los cinco métodos de equilibrio "
                          "límite del programa.")
    p.poner_memoria_texto("observaciones", "Los resultados corresponden a los parámetros de ejemplo.\n- Se recomienda "
                          "verificarlos con los ensayos del sitio antes de usar esta memoria.")

    resultado = calculo.ejecutar(p)
    opciones = memoria.OpcionesMemoria("completo")
    figs = figuras.generar_figuras(p, resultado, str(trabajo / "figuras"), opciones)
    salida = RAIZ / "docs" / "Memoria_ejemplo.pdf"
    shutil.rmtree(salida.with_name("Memoria_ejemplo_archivos"), ignore_errors=True)       # sin restos de versiones anteriores
    r = memoria.generar(p, resultado, str(salida), figs, opciones, perfil=pf, carpeta_perfil=carpeta_perfil)
    print("PDF:", r.pdf, f"(papel {papel})")
    print("CUMPLE" if r.cumple else f"NO CUMPLE ({len(r.fallas)} observaciones)")


if __name__ == "__main__":
    main()
