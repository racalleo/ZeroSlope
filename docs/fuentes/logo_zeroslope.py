"""Genera el ícono y los logos de ZeroSlope: bloque de talud en isométrica con tres estratos.

Salidas en taludes/gui/recursos/ (todas con fondo transparente):
  zeroslope.png / .ico / .svg           ícono del programa, tres tonos de verde de la marca
  zeroslope_mono_negro.png / .svg       monocromático negro, para memorias y documentos
  zeroslope_mono_blanco.png / .svg      monocromático blanco, para fondos oscuros

Uso: python docs/fuentes/logo_zeroslope.py [carpeta_de_salida]
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

VERDE, VERDE_CLARO, VERDE_OSC = "#08FE75", "#7CFFB2", "#05B957"
NEGRO, BLANCO = "#111111", "#FFFFFF"
S = 4          # sobremuestreo del PNG
LADO = 512
HUECO = 9.0    # ancho del corte entre piezas (px de 512)
CONTORNO = 6.5  # contorno negro exterior del ícono a color (más el medio hueco: ~11 px visibles)
NEGRO_ICONO = "#0B0B0B"

SUP = [(0, 70), (38, 70), (78, 28), (100, 28)]  # superficie del terreno (perfil frontal)
ESPESOR, BASE = 16, -20                         # espesor de los estratos y fondo
VX, VY = 28, 18                                 # profundidad (oblicua) del bloque


def _y(x):
    for (a, ya), (b, yb) in zip(SUP, SUP[1:]):
        if a <= x <= b:
            return ya + (yb - ya) * (x - a) / (b - a)


def piezas():
    """[(tipo, [(x, y), ...])] en coordenadas del mundo, de atrás hacia delante."""
    sup = []
    for (xa, ya), (xb, yb) in zip(SUP, SUP[1:]):
        sup.append(("sup", [(xa, ya), (xb, yb), (xb + VX, yb + VY), (xa + VX, ya + VY)]))
    lado = []
    for k in range(3):
        a = _y(100) - ESPESOR * k
        b = _y(100) - ESPESOR * (k + 1) if k < 2 else BASE
        lado.append(("lado", [(100, a), (100, b), (100 + VX, b + VY), (100 + VX, a + VY)]))
    frente = []
    for k in range(3):
        arriba = [(x, y - ESPESOR * k) for x, y in SUP]
        abajo = [(x, y - ESPESOR * (k + 1)) if k < 2 else (x, BASE) for x, y in SUP][::-1]
        frente.append(("frente", arriba + abajo))
    return sup + lado + frente


def a_pixeles(margen=28):
    """Ajusta las piezas al lienzo de 512 px (y hacia abajo), centradas."""
    ps = piezas()
    xs = [x for _, q in ps for x, _ in q]
    ys = [y for _, q in ps for _, y in q]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    esc = min((LADO - 2 * margen) / (x1 - x0), (LADO - 2 * margen) / (y1 - y0))
    ox = (LADO - (x1 - x0) * esc) / 2
    oy = (LADO - (y1 - y0) * esc) / 2
    return [(t, [(ox + (x - x0) * esc, oy + (y1 - y) * esc) for x, y in q]) for t, q in ps]


def colores(mono):
    return {t: mono for t in ("sup", "lado", "frente")} if mono else {"sup": VERDE_CLARO, "lado": VERDE_OSC,
                                                                       "frente": VERDE}


def raster(mono=None):
    pol, col = a_pixeles(), colores(mono)
    im = Image.new("RGBA", (LADO * S, LADO * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if mono is None:  # ícono a color: base negra (contorno exterior y espacios interiores) bajo las piezas verdes
        for _, q in pol:
            pts = [(x * S, y * S) for x, y in q]
            d.polygon(pts, fill=NEGRO_ICONO)
            d.line(pts + [pts[0], pts[1]], fill=NEGRO_ICONO, width=int(2 * CONTORNO * S), joint="curve")
        base = im
        im = Image.new("RGBA", base.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
    for t, q in pol:
        d.polygon([(x * S, y * S) for x, y in q], fill=col[t])
    for _, q in pol:  # los cortes se "borran" con trazo transparente: huecos iguales en toda la figura
        pts = [(x * S, y * S) for x, y in q]
        d.line(pts + [pts[0], pts[1]], fill=(0, 0, 0, 0), width=int(HUECO * S), joint="curve")
    if mono is None:
        base.alpha_composite(im)
        im = base
    return im.resize((LADO, LADO), Image.LANCZOS)


def svg(mono=None):
    pol, col = a_pixeles(), colores(mono)
    pts = lambda q: " ".join(f"{x:.2f},{y:.2f}" for x, y in q)
    relleno = "\n".join(f'    <polygon points="{pts(q)}" fill="{col[t]}"/>' for t, q in pol)
    cortes = "\n".join(f'    <polygon points="{pts(q)}"/>' for _, q in pol)
    base = ""
    if mono is None:  # base negra: contorno exterior y espacios interiores
        formas = "\n".join(f'    <polygon points="{pts(q)}"/>' for _, q in pol)
        base = (f'  <g fill="{NEGRO_ICONO}" stroke="{NEGRO_ICONO}" stroke-width="{2 * CONTORNO}" '
                f'stroke-linejoin="round">\n{formas}\n  </g>\n')
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {LADO} {LADO}" width="{LADO}" height="{LADO}">
  <defs>
    <mask id="cortes" maskUnits="userSpaceOnUse" x="0" y="0" width="{LADO}" height="{LADO}">
      <rect width="{LADO}" height="{LADO}" fill="#fff"/>
      <g fill="none" stroke="#000" stroke-width="{HUECO}" stroke-linejoin="round">
{cortes}
      </g>
    </mask>
  </defs>
{base}  <g mask="url(#cortes)">
{relleno}
  </g>
</svg>
"""


if __name__ == "__main__":
    carpeta = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2] / "taludes/gui/recursos"
    carpeta.mkdir(parents=True, exist_ok=True)
    ico = raster()
    ico.save(carpeta / "zeroslope.png")
    ico.save(carpeta / "zeroslope.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    (carpeta / "zeroslope.svg").write_text(svg(), encoding="utf-8")
    for nombre, color in (("negro", NEGRO), ("blanco", BLANCO)):
        raster(color).save(carpeta / f"zeroslope_mono_{nombre}.png")
        (carpeta / f"zeroslope_mono_{nombre}.svg").write_text(svg(color), encoding="utf-8")
    print("listo:", carpeta)
