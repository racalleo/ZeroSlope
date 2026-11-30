"""Genera el ícono de ZeroSlope (mismo lenguaje visual que el de ZeroBeam): fondo negro redondeado, marco verde y
un talud con tres estratos. Salida: taludes/gui/recursos/zeroslope.png y zeroslope.ico.

Uso: python docs/fuentes/icono_zeroslope.py [carpeta_de_salida]
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

VERDE = (8, 254, 117, 255)
NEGRO = (11, 11, 11, 255)
S = 4  # sobremuestreo para bordes suaves
N = 512 * S


def e(v):
    return int(round(v * S))


def rr(d, caja, radio, **kw):
    d.rounded_rectangle([e(c) for c in caja], radius=e(radio), **kw)


def dibujar() -> Image.Image:
    im = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rr(d, (0, 0, 512, 512), 112, fill=NEGRO)
    rr(d, (112, 80, 400, 432), 64, outline=VERDE, width=e(32))

    # Capa interior: terreno y dos contactos (tres estratos), recortada al hueco del marco
    capa = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    c = ImageDraw.Draw(capa)
    base = [(130, 168), (206, 168), (294, 236), (382, 236)]
    grosor = 20
    for dy in (0, 58, 116):
        pts = [(e(x), e(y + dy)) for x, y in base]
        c.line(pts, fill=VERDE, width=e(grosor), joint="curve")
        for x, y in pts:  # puntas y vértices redondeados
            r = e(grosor / 2)
            c.ellipse((x - r, y - r, x + r, y + r), fill=VERDE)
    mascara = Image.new("L", (N, N), 0)
    rr(ImageDraw.Draw(mascara), (144, 112, 368, 400), 32, fill=255)
    capa.putalpha(Image.composite(capa.getchannel("A"), Image.new("L", (N, N), 0), mascara))
    im.alpha_composite(capa)
    return im.resize((512, 512), Image.LANCZOS)


if __name__ == "__main__":
    salida = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2] / "taludes/gui/recursos"
    salida.mkdir(parents=True, exist_ok=True)
    img = dibujar()
    img.save(salida / "zeroslope.png")
    img.save(salida / "zeroslope.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print("listo:", salida)
