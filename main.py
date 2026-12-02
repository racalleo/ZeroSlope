"""Punto de entrada: python main.py  (o ZeroSlope.exe en el programa instalado).

python main.py --autoprueba <carpeta>   comprueba el programa sin ventanas (cálculo, referencia ACADS 1(c), archivo,
figuras y memoria PDF) y deja el reporte en <carpeta>/autoprueba.txt; código de salida 0 si todo salió bien.
Sin carpeta usa %TEMP%\\ZeroSlope_autoprueba.

Si el programa falla al arrancar, el error queda en %LOCALAPPDATA%\\ZeroSlope\\error.txt (el .exe no tiene consola).
"""
import sys


def _registrar_error() -> None:
    import os
    import traceback
    from datetime import datetime
    try:
        base = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "ZeroSlope")
        os.makedirs(base, exist_ok=True)
        with open(os.path.join(base, "error.txt"), "a", encoding="utf-8") as fh:
            fh.write(f"\n=== {datetime.now():%d/%m/%Y %H:%M:%S} - argumentos: {sys.argv[1:]}\n")
            fh.write(traceback.format_exc())
    except OSError:
        pass


def _autoprueba(args):
    from taludes import autoprueba
    i = args.index("--autoprueba")
    carpeta = args[i + 1] if len(args) > i + 1 else None
    pasos = autoprueba.ejecutar(carpeta)
    for r in pasos:
        print(f"{'OK   ' if r.ok else 'FALLA'} {r.nombre} - {r.detalle}")
    return 0 if all(r.ok for r in pasos) else 1


if __name__ == "__main__":
    try:
        if "--autoprueba" in sys.argv:
            sys.exit(_autoprueba(sys.argv))
        from taludes.gui.app import main
        main()
    except SystemExit:
        raise
    except BaseException:
        _registrar_error()
        raise
