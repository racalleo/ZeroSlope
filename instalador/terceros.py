"""Avisos de licencias de los componentes de terceros que viajan dentro del programa empaquetado.

Genera <dist>/licencias/ con:
- AVISOS_DE_TERCEROS.txt: componente, versión, licencia y sitio de cada uno, más las notas de Qt (LGPL) y Tectonic.
- Una carpeta por paquete con los archivos de licencia que trae su distribución (dist-info).
- LGPL-3.0.txt y GPL-3.0.txt (textos completos, requeridos por Qt for Python).

La versión de cada paquete se lee del entorno con el que se empaqueta, así el aviso nunca queda desfasado.
Uso: python instalador/terceros.py <carpeta del programa empaquetado>
"""
from __future__ import annotations

import importlib.metadata as md
import shutil
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
BASE = AQUI / "licencias_base"

# (distribución, nombre mostrado, licencia, sitio)
PAQUETES = [
    ("PySide6", "Qt for Python (PySide6) y Qt 6", "LGPL-3.0", "https://www.qt.io/qt-for-python"),
    ("shiboken6", "Shiboken6", "LGPL-3.0", "https://www.qt.io/qt-for-python"),
    ("pillow", "Pillow", "MIT-CMU", "https://python-pillow.github.io"),
]

MIT_TECTONIC = """\
Tectonic
Copyright (c) the Tectonic Project contributors.

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
documentation files (the "Software"), to deal in the Software without restriction, including without limitation the
rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit
persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the
Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE
WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR
OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

NOTA_QT = """\
Qt for Python (PySide6) y las bibliotecas de Qt 6 se distribuyen bajo la GNU Lesser General Public License v3
(LGPL-3.0). Se usan sin modificaciones y como bibliotecas dinámicas: están en la carpeta _internal\\PySide6 del
programa y pueden reemplazarse por otra versión compatible. El código fuente de Qt y de Qt for Python se obtiene en
https://download.qt.io y https://code.qt.io. Los textos completos de la LGPL-3.0 y de la GPL-3.0 (a la que la LGPL
remite) están en esta misma carpeta.
"""


def _archivos_licencia(dist: md.Distribution) -> list[Path]:
    claves = ("LICEN", "COPYING", "NOTICE", "AUTHORS")
    salida = []
    for f in dist.files or []:
        nombre = Path(str(f)).name.upper()
        # PySide6 trae además la referencia a la licencia comercial de Qt, que no aplica a esta distribución.
        if "COMMERCIAL" in nombre or str(f).endswith((".py", ".pyc")):
            continue
        if any(k in nombre for k in claves):
            ruta = Path(dist.locate_file(f))
            if ruta.is_file():
                salida.append(ruta)
    return salida


def _version_tectonic(destino: Path) -> str:
    exe = next(destino.rglob("tectonic.exe"), None)
    if exe is None:
        return "-"
    r = subprocess.run([str(exe), "--version"], capture_output=True, text=True, timeout=30)
    return r.stdout.split()[-1] if r.returncode == 0 and r.stdout.strip() else "-"


def generar(destino: Path) -> Path:
    carpeta = destino / "licencias"
    shutil.rmtree(carpeta, ignore_errors=True)
    carpeta.mkdir(parents=True)
    for nombre in ("LGPL-3.0.txt", "GPL-3.0.txt"):
        shutil.copy(BASE / nombre, carpeta / nombre)
    shutil.copy(Path(sys.base_prefix) / "LICENSE.txt", carpeta / "Python_LICENSE.txt")
    (carpeta / "Tectonic_LICENSE.txt").write_text(MIT_TECTONIC, encoding="utf-8")

    py = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    filas = [("Python", py, "PSF-2.0 (incluye OpenSSL, libffi y otros)", "https://www.python.org")]
    for dist_nombre, mostrado, licencia, sitio in PAQUETES:
        try:
            dist = md.distribution(dist_nombre)
        except md.PackageNotFoundError:
            continue
        filas.append((mostrado, dist.version, licencia, sitio))
        sub = carpeta / dist_nombre
        for ruta in _archivos_licencia(dist):
            sub.mkdir(exist_ok=True)
            destino_archivo = sub / ruta.name
            n = 2
            while destino_archivo.exists():
                destino_archivo = sub / f"{ruta.stem}_{n}{ruta.suffix}"
                n += 1
            shutil.copy(ruta, destino_archivo)
    filas.append(("Tectonic (motor LaTeX)", _version_tectonic(destino), "MIT", "https://tectonic-typesetting.github.io"))

    ancho = [max(len(f[i]) for f in filas) for i in range(3)]
    lineas = [
        "COMPONENTES DE TERCEROS INCLUIDOS EN ZEROSLOPE",
        "",
        "ZeroSlope se distribuye junto con los componentes de código abierto que se listan abajo. Cada uno conserva su",
        "propia licencia, cuyo texto está en esta carpeta (una subcarpeta por paquete). La licencia de uso de ZeroSlope",
        "no modifica ni limita los derechos que esas licencias otorgan.",
        "",
        f"{'Componente':{ancho[0]}}  {'Versión':{ancho[1]}}  {'Licencia':{ancho[2]}}  Sitio",
        f"{'-' * ancho[0]}  {'-' * ancho[1]}  {'-' * ancho[2]}  {'-' * 5}",
    ]
    lineas += [f"{a:{ancho[0]}}  {b:{ancho[1]}}  {c:{ancho[2]}}  {d}" for a, b, c, d in filas]
    lineas += [
        "",
        "QT FOR PYTHON",
        NOTA_QT,
        "PAQUETES LATEX",
        "La memoria de cálculo se compila con Tectonic y una caché de paquetes de TeX Live (LaTeX Project Public",
        "License, GPL con excepción de fuentes, SIL Open Font License y otras licencias libres, según cada paquete).",
        "",
        "EMPAQUETADO",
        "El ejecutable se generó con PyInstaller, cuyo cargador se distribuye bajo la GPL-2.0 con una excepción que",
        "permite incluirlo en programas con cualquier licencia.",
    ]
    aviso = carpeta / "AVISOS_DE_TERCEROS.txt"
    aviso.write_text("\n".join(lineas) + "\n", encoding="utf-8-sig")
    return aviso


if __name__ == "__main__":
    print(generar(Path(sys.argv[1])))
