"""Documento LaTeX con la identidad COTA CERO para los PDF de validación y de revisión normativa.

Reutiliza el preámbulo y el texto -> LaTeX de `taludes.memoria` (mismos colores, encabezado y pie). Incluye un
convertidor mínimo de Markdown a LaTeX para los `.md` de `docs/validacion/`: encabezados, párrafos, listas, tablas de
barras, **negrita**, `código` e imágenes. Compila con Tectonic (`memoria.compilar_tex`).

Uso desde otros scripts:  from latex_doc import DocumentoLatex
"""
from __future__ import annotations

import re
import shutil
import sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from taludes import memoria, version  # noqa: E402
from taludes.memoria import Logos, sub, tx  # noqa: E402
from taludes.perfil import PerfilEmpresa  # noqa: E402
from taludes.proyecto import proyecto_nuevo  # noqa: E402

# Los PDF propios (validación, revisión normativa, manual) no dependen del perfil del usuario: llevan un perfil
# explícito de COTA CERO INGENIERÍA (autora), acento Grafito y el logo monocromático de ZeroSlope
PERFIL_COTA_CERO = PerfilEmpresa(nombre=version.EMPRESA, color_acento="#3A3F44",
                                 pie="© {anio} {empresa}. Todos los derechos reservados.", mostrar_zeroslope=False,
                                 papel="A4")
LOGOS_COTA_CERO = Logos(empresa="zeroslope_mono_negro.png")

ANCHO_UTIL_CM = 16.6
_NIVELES = ("section", "subsection", "paragraph")
_TOKEN = re.compile(r"(`[^`]+`|\*\*.+?\*\*)")
_NUMERICA = re.compile(r"^[+\-−]?\d[\d.,]*\s*%?$|^-$|^[+\-−]?\d[\d.,]*\s*(?:s|ms|m)?$")


# --------------------------------------------------------------------------------------------- texto en línea
def _es_operando(token: str) -> bool:
    """Operando de una multiplicación: tiene un dígito o es un símbolo corto (Z, Fa, kh)."""
    return bool(re.fullmatch(r"[\d.,()+\-]*\d[\d.,()+\-]*%?", token)) or (len(token) <= 2 and token.isalpha())


def separadores(texto: str) -> str:
    """" · " usado como separador -> " - ". Se conserva si es una multiplicación (un lado es un número o un
    símbolo corto de fórmula). Ante la duda se conserva: es preferible a cambiar una fórmula."""
    partes = texto.split(" · ")
    if len(partes) == 1:
        return texto
    out = partes[0]
    for sig in partes[1:]:
        izq = out.split()[-1].strip("*`") if out.split() else ""
        der = sig.split()[0].strip("*`.,;:") if sig.split() else ""
        out += (" · " if (_es_operando(izq) or _es_operando(der)) else " - ") + sig
    return out


def _codigo(s: str) -> str:
    """Texto de código: tipo máquina, con puntos donde LaTeX puede partir la línea."""
    t = tx(s)
    t = t.replace("/", r"/\allowbreak{}").replace(r"\_", r"\_\allowbreak{}").replace(".", r".\allowbreak{}")
    return r"{\ttfamily\small " + t + "}"


class Crudo(str):
    """Texto que ya es LaTeX: `inline` lo deja tal cual (por ejemplo, el resultado de `memoria.sub`)."""


def inline(texto: str) -> str:
    """Markdown en línea (`código`, **negrita**) -> LaTeX. El resto pasa por `memoria.tx`."""
    if isinstance(texto, Crudo):
        return str(texto)
    out = []
    for trozo in _TOKEN.split(separadores(str(texto))):
        if not trozo:
            continue
        if trozo.startswith("`") and trozo.endswith("`") and len(trozo) > 2:
            out.append(_codigo(trozo[1:-1]))
        elif trozo.startswith("**") and trozo.endswith("**") and len(trozo) > 4:
            out.append(r"\textbf{" + inline(trozo[2:-2]) + "}")
        else:
            out.append(sub(trozo))
    return "".join(out)


# --------------------------------------------------------------------------------------------- tablas
def _celdas(linea: str) -> list[str]:
    s = linea.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip() for c in s.split("|")]


def _alineaciones(sep: list[str], cuerpo: list[list[str]]) -> list[str]:
    out = []
    for j, marca in enumerate(sep):
        m = marca.strip()
        if m.startswith(":") and m.endswith(":"):
            out.append("c")
        elif m.endswith(":"):
            out.append("r")
        elif m.startswith(":"):
            out.append("l")
        else:
            col = [f[j] for f in cuerpo if j < len(f) and f[j]]
            out.append("c" if col and all(_NUMERICA.match(c) for c in col) else "l")
    return out


def tabla_markdown(cabecera: list[str], cuerpo: list[list[str]], alin: list[str], titulo: str = "") -> str:
    """longtable con columnas p{} de ancho proporcional al contenido; letra más chica si hay muchas columnas."""
    n = len(cabecera)
    cuerpo = [(f + [""] * n)[:n] for f in cuerpo]
    pesos = []
    for j in range(n):
        textos = [cabecera[j]] + [f[j] for f in cuerpo]
        mayor = max(len(t) for t in textos)
        palabra = max((len(w) for t in textos for w in t.split()), default=1)
        pesos.append(max(min(mayor, 38), palabra + 1, min(mayor, 14) + 1, 4))
    tam = r"\footnotesize" if n <= 6 else r"\scriptsize"
    sep_cm = 2 * 0.106
    disponible = ANCHO_UTIL_CM - n * sep_cm - 0.2
    car = 0.17 if n > 6 else 0.2          # ancho aproximado de un carácter (cm)
    minimos = []
    for j in range(n):
        palabra = max((len(w) for t in [cabecera[j]] + [f[j] for f in cuerpo] for w in t.split()), default=1)
        minimos.append(min(palabra, 14) * car + 0.15)
    suma_min = sum(minimos)
    if suma_min >= disponible:              # no caben ni los mínimos: se reducen en proporción
        ancho = [m * disponible / suma_min for m in minimos]
    else:
        extra = disponible - suma_min
        ancho = [m + extra * p / sum(pesos) for m, p in zip(minimos, pesos)]
    letra = {"l": r"\raggedright", "r": r"\raggedleft", "c": r"\centering"}
    spec = "".join(rf">{{{letra[a]}\arraybackslash}}p{{{w:.2f}cm}}" for a, w in zip(alin, ancho))
    cab = " & ".join(rf"\textbf{{{inline(c)}}}" for c in cabecera) + r" \\"
    lin = [r"\begingroup" + tam + r"\setlength{\tabcolsep}{3pt}\rowcolors{2}{white}{grisclaro}",
           rf"\begin{{longtable}}{{@{{}}{spec}@{{}}}}"]
    if titulo:
        lin.append(rf"\caption{{{inline(titulo)}}}\\")
    lin += [r"\toprule", cab, r"\midrule\endfirsthead", r"\toprule", cab, r"\midrule\endhead",
            r"\bottomrule\endfoot"]
    for fila in cuerpo:
        lin.append(" & ".join(inline(c) for c in fila) + r" \\")
    lin += [r"\end{longtable}", r"\endgroup"]
    return "\n".join(lin)


# --------------------------------------------------------------------------------------------- Markdown -> LaTeX
def markdown(texto: str, base: Path | str = ".", desplazar: int = 0,
             imagenes: list[tuple[str, str]] | None = None) -> str:
    """Convierte un texto Markdown (subconjunto) a LaTeX.

    `desplazar`: los encabezados `#` pasan a un nivel más abajo (0: \\section, 1: \\subsection, 2: \\paragraph).
    `imagenes`: se le agregan (ruta de origen, nombre de archivo en la carpeta de compilación) por cada imagen.
    """
    base = Path(base)
    imagenes = imagenes if imagenes is not None else []
    lineas = texto.splitlines()
    out: list[str] = []
    i = 0
    parrafo: list[str] = []

    def cerrar_parrafo():
        if parrafo:
            out.append(inline(" ".join(parrafo)) + "\n")
            parrafo.clear()

    while i < len(lineas):
        ln = lineas[i]
        s = ln.strip()
        if not s:
            cerrar_parrafo()
            i += 1
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", s)
        if m:
            cerrar_parrafo()
            nivel = min(len(m.group(1)) - 1 + desplazar, len(_NIVELES) - 1)
            out.append(rf"\{_NIVELES[nivel]}{{{inline(m.group(2))}}}")
            i += 1
            continue
        m = re.match(r"^!\[(.*?)\]\((.+?)\)$", s)
        if m:
            cerrar_parrafo()
            origen = (base / m.group(2)).resolve()
            nombre = f"img_{len(imagenes) + 1}_{origen.name}"
            imagenes.append((str(origen), nombre))
            cap = rf"\caption{{{inline(m.group(1))}}}" if m.group(1) else ""
            out.append(r"\begin{figure}[H]\centering\includegraphics[width=\linewidth,height=0.42\textheight,"
                       rf"keepaspectratio]{{{nombre}}}{cap}\end{{figure}}")
            i += 1
            continue
        if s.startswith("|"):
            cerrar_parrafo()
            bloque = []
            while i < len(lineas) and lineas[i].strip().startswith("|"):
                bloque.append(lineas[i])
                i += 1
            filas = [_celdas(b) for b in bloque]
            if len(filas) >= 2 and all(re.fullmatch(r":?-{2,}:?|:?-+:?", c.strip()) for c in filas[1]):
                cab, sep, cuerpo = filas[0], filas[1], filas[2:]
                out.append(tabla_markdown(cab, cuerpo, _alineaciones(sep, cuerpo)))
            else:
                n = max(len(f) for f in filas)
                out.append(tabla_markdown(filas[0], filas[1:], ["l"] * n))
            continue
        m = re.match(r"^([-*]|\d+\.)\s+(.*)$", s)
        if m:
            cerrar_parrafo()
            ordenada = m.group(1)[0].isdigit()
            items: list[str] = []
            while i < len(lineas):
                mm = re.match(r"^\s*([-*]|\d+\.)\s+(.*)$", lineas[i])
                if mm:
                    items.append(mm.group(2).strip())
                elif lineas[i].strip() and lineas[i].startswith("  ") and items:
                    items[-1] += " " + lineas[i].strip()
                else:
                    break
                i += 1
            ent = "enumerate" if ordenada else "itemize"
            out.append(rf"\begin{{{ent}}}[itemsep=1pt,topsep=2pt]" + "\n"
                       + "\n".join(rf"\item {inline(t)}" for t in items) + "\n" + rf"\end{{{ent}}}")
            continue
        parrafo.append(s)
        i += 1
    cerrar_parrafo()
    return "\n\n".join(out)


# --------------------------------------------------------------------------------------------- documento
class DocumentoLatex:
    """Acumula el cuerpo LaTeX, escribe `<nombre>_archivos/` y compila con la portada y el pie de la marca."""

    def __init__(self, titulo: str, subtitulo: str, datos_portada: list[tuple[str, str]] | None = None):
        self.titulo, self.subtitulo = titulo, subtitulo
        self.datos = datos_portada or []
        self.cuerpo: list[str] = []
        self.imagenes: list[tuple[str, str]] = []

    # --- contenido
    def seccion(self, titulo: str) -> None:
        self.cuerpo.append(rf"\section{{{inline(titulo)}}}")

    def subseccion(self, titulo: str) -> None:
        self.cuerpo.append(rf"\subsection{{{inline(titulo)}}}")

    def texto(self, md: str, base: Path | str = ".", desplazar: int = 1) -> None:
        """Markdown (subconjunto) como contenido; los encabezados bajan `desplazar` niveles."""
        self.cuerpo.append(markdown(md, base, desplazar, self.imagenes))

    def archivo_md(self, ruta: Path | str, desplazar: int = 1, sin_titulo: bool = False) -> None:
        """Un `.md` como contenido. `sin_titulo`: omite su primer encabezado `#` (el documento ya pone el suyo)."""
        ruta = Path(ruta)
        texto = ruta.read_text(encoding="utf-8")
        if sin_titulo:
            texto = re.sub(r"\A\s*#[^\n]*\n", "", texto)
            # la línea "Generado por <script>..." es del repositorio, no del documento (el PDF ya lo dice una vez)
            texto = re.sub(r"\A\s*Generado por [^\n]*\n", "", texto)
        self.texto(texto, ruta.parent, desplazar)

    def latex_crudo(self, tex: str) -> None:
        self.cuerpo.append(tex)

    def tabla(self, cabecera: list[str], filas: list[list], alin: list[str] | None = None, titulo: str = "") -> None:
        cab = [c if isinstance(c, Crudo) else str(c) for c in cabecera]
        cuerpo = [[c if isinstance(c, Crudo) else str(c) for c in f] for f in filas]
        self.cuerpo.append(tabla_markdown(cab, cuerpo, alin or _alineaciones([""] * len(cab), cuerpo), titulo))

    def salto(self) -> None:
        self.cuerpo.append(r"\newpage")

    # --- documento
    def portada(self) -> str:
        filas = "".join(rf"\textbf{{{inline(a)}}} & {inline(b)} \\ " for a, b in self.datos)
        return rf"""\begin{{titlepage}}\thispagestyle{{empty}}
\noindent\includegraphics[width=3.6cm]{{zeroslope_mono_negro.png}}\par\vspace{{1.6cm}}
{{\color{{acento}}\rule{{\linewidth}}{{3pt}}}}\par\vspace{{4mm}}
{{\Huge\bfseries {tx(self.titulo.upper())}}}\par\vspace{{4mm}}
{{\Large {tx(self.subtitulo)}}}\par\vspace{{4mm}}
{{\color{{grislinea}}\rule{{\linewidth}}{{1pt}}}}\par\vspace{{1cm}}
\begin{{tabularx}}{{\linewidth}}{{@{{}}>{{\raggedright}}p{{4.4cm}}X@{{}}}}
\textbf{{Programa}} & {tx(version.PRODUCTO)}, versión {tx(version.VERSION)} \\
{filas}\textbf{{Fecha}} & {date.today():%d/%m/%Y} \\
\end{{tabularx}}
\vfill{{\color{{acento}}\rule{{\linewidth}}{{3pt}}}}\par
{{\footnotesize\color{{gris}} © {date.today().year} {version.EMPRESA}. Todos los derechos reservados.}}
\end{{titlepage}}
\setcounter{{page}}{{2}}
\tableofcontents
\newpage"""

    def latex(self) -> str:
        pre = memoria.preambulo(proyecto_nuevo(), self.titulo, PERFIL_COTA_CERO, LOGOS_COTA_CERO)
        pre += "\\makeatletter\\g@addto@macro\\UrlBreaks{\\do\\-\\do\\.\\do\\_}\\makeatother\n"
        return "\n\n".join([pre, r"\begin{document}", self.portada(), *self.cuerpo, r"\end{document}"]) + "\n"

    def compilar(self, salida_pdf: Path | str) -> Path:
        """Escribe `<nombre>_archivos/` (tex, logo, imágenes), compila y deja el PDF en `salida_pdf`."""
        salida_pdf = Path(salida_pdf).resolve()
        carpeta = salida_pdf.with_name(salida_pdf.stem + "_archivos")
        carpeta.mkdir(parents=True, exist_ok=True)
        shutil.copy(memoria.RECURSOS / "zeroslope_mono_negro.png", carpeta / "zeroslope_mono_negro.png")
        for origen, nombre in self.imagenes:
            shutil.copy(origen, carpeta / nombre)
        ruta_tex = carpeta / (salida_pdf.stem + ".tex")
        ruta_tex.write_text(self.latex(), encoding="utf-8")
        pdf, _log = memoria.compilar_tex(str(ruta_tex))
        shutil.copy(pdf, salida_pdf)
        return salida_pdf


__all__ = ["Crudo", "DocumentoLatex", "markdown", "inline", "separadores", "tabla_markdown"]
