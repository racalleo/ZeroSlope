r"""Perfil de empresa del usuario (logo, datos, color de acento, pie y papel) en %LOCALAPPDATA%\ZeroSlope\perfil\.

Sin Qt. Es global del equipo: vale para todos los proyectos y no forma parte del archivo .talud.
Tolera archivo ausente o dañado (devuelve los valores por omisión). Toda función acepta `carpeta` para que las pruebas
no toquen el perfil real.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, fields
from datetime import date
from pathlib import Path

from . import rutas

NOMBRE_ARCHIVO = "perfil.json"
NOMBRE_LOGO = "logo.png"
MAX_BYTES_LOGO = 8 * 1024 * 1024
MIN_LADO_LOGO = 100
MAX_ANCHO_LOGO = 2000
EXTENSIONES_LOGO = (".png", ".jpg", ".jpeg", ".svg")
PAPELES = ("A4", "Carta")
CONTRASTE_MINIMO = 4.5

PALETA_ACENTO: tuple[tuple[str, str], ...] = (
    ("Negro", "#222222"),
    ("Grafito", "#3A3F44"),
    ("Gris piedra", "#5B5B5B"),
    ("Azul acero", "#3B5B7A"),
    ("Verde bosque", "#2F5D50"),
    ("Burdeos", "#6B2D3C"),
    ("Ocre", "#8A6A2F"),
)


@dataclass
class PerfilEmpresa:
    nombre: str = ""
    direccion: str = ""
    telefono: str = ""
    correo: str = ""
    web: str = ""
    color_acento: str = "#222222"
    pie: str = ""
    mostrar_zeroslope: bool = True
    papel: str = "A4"


def carpeta_defecto() -> Path:
    d = rutas.datos_usuario() / "perfil"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _carpeta(carpeta) -> Path:
    if carpeta is None:
        return carpeta_defecto()
    c = Path(carpeta)
    c.mkdir(parents=True, exist_ok=True)
    return c


def _luminancia(hexa: str) -> float:
    def canal(i):
        v = int(hexa[1 + 2 * i:3 + 2 * i], 16) / 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * canal(0) + 0.7152 * canal(1) + 0.0722 * canal(2)


def validar_color(texto: str) -> str:
    """Normaliza "#RRGGBB" en mayúsculas; ValueError (en español) si no es válido o no contrasta con el texto blanco."""
    t = (texto or "").strip()
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", t):
        raise ValueError("El color debe tener el formato #RRGGBB (por ejemplo #3A3F44).")
    t = t.upper()
    contraste = 1.05 / (_luminancia(t) + 0.05)
    if contraste < CONTRASTE_MINIMO:
        raise ValueError("El color es demasiado claro: el texto blanco sobre él no se leería. Elija uno más oscuro.")
    return t


def cargar(carpeta=None) -> PerfilEmpresa:
    perfil = PerfilEmpresa()
    try:
        with open(_carpeta(carpeta) / NOMBRE_ARCHIVO, encoding="utf-8") as f:
            leido = json.load(f)
    except (OSError, ValueError):
        return perfil
    if not isinstance(leido, dict):
        return perfil
    for campo in fields(PerfilEmpresa):
        if campo.name not in leido:
            continue
        v = leido[campo.name]
        if campo.name == "mostrar_zeroslope":
            if isinstance(v, bool):
                perfil.mostrar_zeroslope = v
        elif not isinstance(v, str):
            continue
        elif campo.name == "color_acento":
            try:
                perfil.color_acento = validar_color(v)
            except ValueError:
                pass
        elif campo.name == "papel":
            if v in PAPELES:
                perfil.papel = v
        else:
            setattr(perfil, campo.name, v)
    return perfil


def guardar(perfil: PerfilEmpresa, carpeta=None) -> None:
    destino = _carpeta(carpeta) / NOMBRE_ARCHIVO
    with open(destino, "w", encoding="utf-8") as f:
        json.dump(asdict(perfil), f, indent=2, ensure_ascii=False)


def ruta_logo(carpeta=None) -> Path | None:
    r = _carpeta(carpeta) / NOMBRE_LOGO
    return r if r.is_file() else None


def importar_logo(origen, carpeta=None, convertir_svg=None) -> Path:
    """Valida la imagen y la guarda como perfil/logo.png (PNG con alfa, ancho máximo 2000 px)."""
    from PIL import Image, UnidentifiedImageError

    ruta = Path(origen)
    if not ruta.is_file():
        raise ValueError("No se encontró el archivo del logo.")
    ext = ruta.suffix.lower()
    if ext not in EXTENSIONES_LOGO:
        raise ValueError("El logo debe ser un archivo PNG, JPG o SVG.")
    if ruta.stat().st_size > MAX_BYTES_LOGO:
        raise ValueError("El archivo del logo pesa más de 8 MB.")
    if ext == ".svg":
        if convertir_svg is None:
            raise ValueError("No se puede leer un logo SVG en este entorno. Use PNG o JPG.")
        try:
            ruta = Path(convertir_svg(ruta, MAX_ANCHO_LOGO))
        except Exception as e:  # noqa: BLE001 - se informa al usuario sin traza
            raise ValueError(f"No se pudo leer el logo SVG: {e}") from None
    try:
        with Image.open(ruta) as img:
            img.load()
            im = img.convert("RGBA")
    except (UnidentifiedImageError, OSError):
        raise ValueError("El archivo no es una imagen válida.") from None
    if im.width < MIN_LADO_LOGO or im.height < MIN_LADO_LOGO:
        raise ValueError(f"El logo es demasiado pequeño: debe medir al menos {MIN_LADO_LOGO} x {MIN_LADO_LOGO} px.")
    if im.width > MAX_ANCHO_LOGO:
        alto = max(1, round(im.height * MAX_ANCHO_LOGO / im.width))
        im = im.resize((MAX_ANCHO_LOGO, alto), Image.LANCZOS)
    destino = _carpeta(carpeta) / NOMBRE_LOGO
    im.save(destino, format="PNG")
    return destino


def quitar_logo(carpeta=None) -> None:
    r = ruta_logo(carpeta)
    if r is not None:
        r.unlink()


class _Seguro(dict):
    def __missing__(self, clave):
        return "{" + clave + "}"


def pie_formateado(perfil: PerfilEmpresa, datos_proyecto: dict, hoy: date | None = None) -> str:
    """Sustituye {empresa} {proyecto} {fecha} {anio}; una variable desconocida se deja tal cual."""
    hoy = hoy or date.today()
    valores = _Seguro(
        empresa=perfil.nombre,
        proyecto=(datos_proyecto or {}).get("proyecto", ""),
        fecha=hoy.strftime("%d/%m/%Y"),
        anio=str(hoy.year),
    )
    texto = perfil.pie or ""
    return re.sub(r"\{(\w+)\}", lambda m: str(valores[m.group(1)]), texto)
