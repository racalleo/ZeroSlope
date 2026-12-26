# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller: ZeroSlope en modo una carpeta (instalador/dist/ZeroSlope/ZeroSlope.exe).

Uso (desde la raíz del proyecto): python -m PyInstaller instalador/zeroslope.spec --distpath instalador/dist
         --workpath instalador/build --noconfirm
La carpeta «ayuda» (PDF) la copia instalador/construir.py junto a ZeroSlope.exe después de compilar.
"""
from pathlib import Path

RAIZ = Path(SPECPATH).parent  # noqa: F821 (SPECPATH lo define PyInstaller)
TECTONIC = Path(r"C:\Users\andre\tools\tectonic\tectonic.exe")

datas = [
    (str(RAIZ / "taludes" / "gui" / "recursos"), "taludes/gui/recursos"),
    (str(RAIZ / "instalador" / "tectonic_cache"), "taludes/tectonic_cache"),
    (str(TECTONIC), "taludes/bin"),
]
hiddenimports = []
excludes = [
    "tkinter", "pytest", "IPython", "matplotlib", "numpy", "scipy", "pandas",
    "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtWebEngineQuick", "PySide6.QtWebChannel",
    "PySide6.QtWebSockets", "PySide6.QtQuick", "PySide6.QtQuickWidgets", "PySide6.QtQuick3D", "PySide6.QtQml",
    "PySide6.Qt3DCore", "PySide6.Qt3DRender", "PySide6.Qt3DExtras", "PySide6.Qt3DInput", "PySide6.Qt3DLogic",
    "PySide6.Qt3DAnimation", "PySide6.QtMultimedia", "PySide6.QtMultimediaWidgets", "PySide6.QtCharts",
    "PySide6.QtDataVisualization", "PySide6.QtGraphs", "PySide6.QtPdf", "PySide6.QtPdfWidgets", "PySide6.QtBluetooth",
    "PySide6.QtNfc", "PySide6.QtPositioning", "PySide6.QtLocation", "PySide6.QtSensors", "PySide6.QtSerialPort",
    "PySide6.QtRemoteObjects", "PySide6.QtScxml", "PySide6.QtSql", "PySide6.QtTest", "PySide6.QtDesigner",
    "PySide6.QtHelp", "PySide6.QtSpatialAudio", "PySide6.QtTextToSpeech", "PySide6.QtHttpServer",
]

a = Analysis(  # noqa: F821
    [str(RAIZ / "main.py")],
    pathex=[str(RAIZ)],
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=excludes,
    noarchive=False,
)
pyz = PYZ(a.pure)  # noqa: F821
exe = EXE(  # noqa: F821
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="ZeroSlope",
    icon=str(RAIZ / "taludes" / "gui" / "recursos" / "zeroslope.ico"),
    version=str(RAIZ / "instalador" / "version_info.txt"),
    console=False,
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="ZeroSlope", upx=False)  # noqa: F821
