"""Construye el instalador Setup_ZeroSlope_1.0.0.exe (PyInstaller + Inno Setup 6).

Pasos: imágenes del asistente, PDF de ayuda (se omite con --sin-ayuda si ya están los 4), PyInstaller, carpeta ayuda
(solo los PDF), licencia y avisos de terceros junto al .exe, autoprueba del .exe empaquetado (código 0 o aborta) e
Inno Setup.
Uso: python instalador/construir.py [--sin-ayuda]
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(AQUI))


def iscc() -> str:
    candidatos = [Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Inno Setup 6" / "ISCC.exe",
                  Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Inno Setup 6" / "ISCC.exe",
                  Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Inno Setup 6" / "ISCC.exe"]
    for c in candidatos:
        if c.exists():
            return str(c)
    raise SystemExit("No se encontró Inno Setup 6 (ISCC.exe). Instálelo desde https://jrsoftware.org/isdl.php")


def con_bom(ruta: Path) -> None:
    """Inno Setup reconoce UTF-8 (tildes, ñ, ©) solo con BOM."""
    datos = ruta.read_bytes()
    if not datos.startswith(b"\xef\xbb\xbf"):
        ruta.write_bytes(b"\xef\xbb\xbf" + datos)


def correr(args, **kw):
    print("  $", " ".join(str(a) for a in args))
    r = subprocess.run([str(a) for a in args], **kw)
    if r.returncode != 0:
        raise SystemExit(f"falló: {args[0]} (código {r.returncode})")


def main():
    from taludes import ayuda
    import imagenes
    import terceros
    print("1. Imágenes del asistente")
    imagenes.generar()
    for f in ("zeroslope.iss", "licencia.txt", "LEEME_INSTALACION.txt"):
        con_bom(AQUI / f)
    print("2. PDF de ayuda")
    faltan = [n for _t, n in ayuda.DOCUMENTOS if not (ayuda.carpeta() / n).exists()]
    if "--sin-ayuda" not in sys.argv or faltan:
        correr([sys.executable, RAIZ / "docs" / "fuentes" / "generar_ayuda.py"], cwd=RAIZ)
    print("3. PyInstaller")
    correr([sys.executable, "-m", "PyInstaller", AQUI / "zeroslope.spec", "--distpath", AQUI / "dist", "--workpath",
            AQUI / "build", "--noconfirm", "--log-level", "WARN"], cwd=RAIZ)
    dist = AQUI / "dist" / "ZeroSlope"
    destino_ayuda = dist / "ayuda"
    shutil.rmtree(destino_ayuda, ignore_errors=True)
    destino_ayuda.mkdir()
    for pdf in ayuda.carpeta().glob("*.pdf"):          # solo los PDF, no las carpetas *_archivos
        shutil.copy(pdf, destino_ayuda / pdf.name)
    shutil.copy(AQUI / "licencia.txt", dist / "LICENCIA.txt")
    terceros.generar(dist)
    print("4. Autoprueba del programa empaquetado")
    prueba = AQUI / "build" / "autoprueba"
    shutil.rmtree(prueba, ignore_errors=True)
    local = AQUI / "build" / "localappdata"           # nunca toca el %LOCALAPPDATA% real
    shutil.rmtree(local, ignore_errors=True)
    local.mkdir(parents=True)
    correr([dist / "ZeroSlope.exe", "--autoprueba", prueba], env={**os.environ, "LOCALAPPDATA": str(local)})
    print((prueba / "autoprueba.txt").read_text(encoding="utf-8"))
    print("5. Instalador de ZeroSlope")
    correr([iscc(), "/Q", AQUI / "zeroslope.iss"])
    tam = sum(f.stat().st_size for f in dist.rglob("*") if f.is_file()) / 1e6
    print(f"\nPrograma: {tam:.0f} MB")
    for s in (AQUI / "salida").glob("*.exe"):
        print(f"{s.name}: {s.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
