"""Memoria de cálculo del análisis de estabilidad en LaTeX (compilada a PDF con Tectonic). Sin Qt.

Contenido (diseño aprobado, sección 10):
  Portada - Índice - 1 Información general - 2 Datos de diseño - 3 Sismo y criterios de la norma - 4 Análisis -
  5 Resultados - 6 Resumen y conclusiones - Anexos (notación y referencias).

La memoria no recalcula nada: usa el `ResultadoCalculo` que ya tiene el programa (y el `Proyecto` para los datos
de entrada). Las figuras las genera la interfaz (gui/figuras.py) y se pasan como rutas a archivos PNG.
Fórmulas: docs/bases_de_calculo.md, secciones 2 a 6. Se copia y adapta la memoria de ZeroBeam.
Identidad: COTA CERO INGENIERÍA (logo, verde #08FE75 con negro); separadores con guion, nunca punto medio.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from . import rutas, version
from .calculo import CONDICIONES, METODOS, ResultadoCalculo
from .formato import estado_texto, fs_texto, kh_texto, margen_texto, num, num_corto
from .proyecto import Proyecto

RECURSOS = Path(__file__).parent / "gui" / "recursos"
EMPRESA = version.EMPRESA
NOMBRE_CONDICION = dict(CONDICIONES)
NOMBRE_METODO = dict(METODOS)
NIVELES = ("completo", "resumido")


@dataclass
class OpcionesMemoria:
    """Qué lleva la memoria. `completo`: fórmulas, sustituciones y tabla de dovelas completa; `resumido`: tablas y
    totales."""

    nivel: str = "completo"
    incluir_mapa: bool = True
    incluir_dovelas: bool = True

    def __post_init__(self) -> None:
        if self.nivel not in NIVELES:
            raise ValueError(f"el nivel de la memoria debe ser 'completo' o 'resumido' (se recibió {self.nivel!r})")

    @property
    def completo(self) -> bool:
        return self.nivel == "completo"


@dataclass
class ResultadoMemoria:
    pdf: str | None
    tex: str
    log: str
    cumple: bool
    fallas: list[str]


# --------------------------------------------------------------------------------------------- texto -> LaTeX
_ESPECIALES = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_",
               "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
# símbolo -> cuerpo en modo matemático
_MATEMATICA = {
    "α": r"\alpha", "β": r"\beta", "γ": r"\gamma", "δ": r"\delta", "ε": r"\varepsilon", "η": r"\eta",
    "θ": r"\theta", "λ": r"\lambda", "μ": r"\mu", "π": r"\pi", "ρ": r"\rho", "σ": r"\sigma", "τ": r"\tau",
    "φ": r"\phi", "ϕ": r"\phi", "ψ": r"\psi", "ω": r"\omega", "Δ": r"\Delta", "Σ": r"\Sigma", "∑": r"\Sigma",
    "Ω": r"\Omega", "≥": r"\geq", "≤": r"\leq", "≈": r"\approx", "≠": r"\neq", "→": r"\rightarrow",
    "←": r"\leftarrow", "⇒": r"\Rightarrow", "√": r"\surd", "∞": r"\infty", "−": "-", "·": r"\cdot",
    "×": r"\times", "±": r"\pm", "°": r"^{\circ}", "²": "^{2}", "³": "^{3}", "′": "'",
    "₀": "_{0}", "₁": "_{1}", "₂": "_{2}", "₃": "_{3}", "₄": "_{4}", "₅": "_{5}", "₆": "_{6}", "₇": "_{7}",
    "₈": "_{8}", "₉": "_{9}",
}
_TEXTO = {"✔": r"\ok{}", "✖": r"\mal{}", "⚠": r"\aviso{}", "ℹ": r"\info{}", "■": r"\textbullet{}",
          "▶": r"\textbullet{}", "…": r"\ldots{}"}


def _fichas(s) -> list[tuple[str, str]]:
    """Texto plano -> lista de fichas ("t", texto LaTeX) o ("m", cuerpo matemático)."""
    out: list[tuple[str, str]] = []
    for ch in str(s):
        if ch in _ESPECIALES:
            out.append(("t", _ESPECIALES[ch]))
        elif ch in _MATEMATICA:
            out.append(("m", _MATEMATICA[ch]))
        elif ch in _TEXTO:
            out.append(("t", _TEXTO[ch]))
        else:
            out.append(("t", ch))
    return out


def _unir(fichas: list[tuple[str, str]]) -> str:
    """Une las fichas; las matemáticas contiguas van en un solo $...$."""
    out: list[str] = []
    mate: list[str] = []
    for tipo, texto in fichas:
        if tipo == "m":
            mate.append(texto)
            continue
        if mate:
            out.append("$" + "".join(mate) + "$")
            mate = []
        out.append(texto)
    if mate:
        out.append("$" + "".join(mate) + "$")
    return "".join(out)


def tx(s) -> str:
    """Texto plano del programa -> LaTeX: escapa los caracteres especiales y pasa los símbolos a modo matemático.
    El guion bajo se escapa (`\\_`); para subíndices use `sub()`."""
    return _unir(_fichas(s))


_SUB = re.compile(r"([^\s_]+_[A-Za-z0-9]+)")


def sub(s) -> str:
    """Como `tx`, pero convierte `x_abc` (un símbolo, guion bajo y letras o dígitos) en x con subíndice en romano:
    `sub("γ_nat")` -> `$\\gamma_{\\mathrm{nat}}$`."""
    fichas: list[tuple[str, str]] = []
    for trozo in _SUB.split(str(s)):
        if _SUB.fullmatch(trozo):
            base, _, indice = trozo.rpartition("_")
            fichas += _fichas(base) + [("m", r"_{\mathrm{" + indice + "}}")]
        else:
            fichas += _fichas(trozo)
    return _unir(fichas)


def lista_avisos(textos, nivel: str = "aviso") -> str:
    """Lista con el icono de aviso (o de error) para los avisos del motor y de la capa de cálculo."""
    textos = list(textos)
    if not textos:
        return ""
    icono = {"aviso": r"\aviso{}", "error": r"\mal{}", "info": r"\info{}", "ok": r"\ok{}"}[nivel]
    lin = [r"\begin{itemize}[leftmargin=1.6em,itemsep=1pt,topsep=3pt]"]
    lin += [rf"\item[{icono}] {{\small {tx(t)}}}" for t in textos]
    lin.append(r"\end{itemize}")
    return "\n".join(lin)


def _cabecera(columnas) -> str:
    return " & ".join(rf"\textbf{{{t}}}" for t, _ in columnas) + r" \\"


def tabla(columnas: list[tuple[str, str]], filas: list[list], titulo: str = "", pie: str = "",
          colores: list[str | None] | None = None, tam: str = r"\small") -> str:
    """Tabla con booktabs en un flotante [H]. columnas: (título, alineación l/c/r). Las celdas ya vienen en LaTeX."""
    spec = "".join(a for _, a in columnas)
    lin = [r"\begin{table}[H]\centering" + tam]
    if titulo:
        lin.append(rf"\caption{{{titulo}}}")
    lin += [rf"\begin{{tabular}}{{{spec}}}", r"\toprule", _cabecera(columnas), r"\midrule"]
    colores = colores or [None] * len(filas)
    for fila, color in zip(filas, colores):
        pref = rf"\rowcolor{{{color}}}" if color else ""
        lin.append(pref + " & ".join(str(c) for c in fila) + r" \\")
    lin += [r"\bottomrule", r"\end{tabular}"]
    if pie:
        lin.append(rf"\par\smallskip{{\footnotesize\color{{gris}} {pie}}}")
    lin.append(r"\end{table}")
    return "\n".join(lin)


def tabla_larga(columnas: list[tuple[str, str]], filas: list[list], titulo: str, totales: list | None = None,
                pie: str = "", tam: str = r"\scriptsize") -> str:
    """Tabla que puede partirse entre páginas (longtable), con el encabezado repetido. `totales`: fila final."""
    spec = "".join(a for _, a in columnas)
    cab = _cabecera(columnas)
    lin = [r"\begingroup" + tam + r"\setlength{\tabcolsep}{3.5pt}",
           rf"\begin{{longtable}}{{{spec}}}",
           rf"\caption{{{titulo}}}\\", r"\toprule", cab, r"\midrule", r"\endfirsthead",
           rf"\caption[]{{{titulo} (continuación)}}\\", r"\toprule", cab, r"\midrule", r"\endhead",
           r"\bottomrule", r"\endfoot"]
    for fila in filas:
        lin.append(" & ".join(str(c) for c in fila) + r" \\")
    if totales is not None:
        lin.append(r"\midrule")
        lin.append(r"\rowcolor{grisclaro}" + " & ".join(str(c) for c in totales) + r" \\")
    lin += [r"\end{longtable}", r"\endgroup"]
    if pie:
        lin.append(rf"{{\footnotesize\color{{gris}} {pie}}}")
    return "\n".join(lin)


def figura(ruta: str | None, titulo: str, ancho: str = r"\linewidth") -> str:
    """Figura centrada con título; "" si no hay archivo (la memoria sigue sin ella)."""
    if not ruta or not os.path.exists(ruta):
        return ""
    nombre = Path(ruta).name
    return (r"\begin{figure}[H]\centering" + rf"\includegraphics[width={ancho}]{{{nombre}}}"
            + rf"\caption{{{titulo}}}\end{{figure}}")


# --------------------------------------------------------------------------------------------- veredicto
def veredicto(resultado: ResultadoCalculo) -> tuple[bool, list[str]]:
    """Estado global (True = CUMPLE) y la lista de incumplimientos. Exige que cumplan los dos métodos en las dos
    condiciones; un método sin resultado cuenta como incumplimiento (no se puede afirmar que cumple)."""
    fallas: list[str] = []
    for cond_clave, cond_nombre in CONDICIONES:
        cond = resultado.condicion_de(cond_clave)
        for met_clave, met_nombre in METODOS:
            v = cond.verificacion(met_clave)
            if v.cumple:
                continue
            if v.fs is None:
                fallas.append(f"{cond_nombre}, {met_nombre}: sin resultado (el método no dio solución).")
            else:
                fallas.append(f"{cond_nombre}, {met_nombre}: FS = {fs_texto(v.fs)} es menor que el mínimo "
                              f"{num(v.minimo, 2)} ({estado_texto(v.estado).lower()}).")
    return not fallas, fallas


# --------------------------------------------------------------------------------------------- preámbulo
def titulo_documento(proyecto: Proyecto) -> str:
    numero = proyecto.datos.get("numero_memoria", "").strip()
    return "Memoria de cálculo" + (f" Nº {numero}" if numero else "")


def preambulo(proyecto: Proyecto, titulo_doc: str) -> str:
    nombre = proyecto.datos.get("proyecto", "").strip()
    return rf"""\documentclass[11pt,a4paper]{{article}}
\usepackage{{fontspec}}
\setmainfont{{texgyreheros}}[Extension=.otf,UprightFont=*-regular,BoldFont=*-bold,ItalicFont=*-italic,BoldItalicFont=*-bolditalic,Scale=0.92]
\usepackage[spanish,es-tabla,es-noshorthands]{{babel}}
\usepackage[a4paper,top=2.6cm,bottom=2.3cm,left=2.2cm,right=2.0cm,headheight=1.3cm,headsep=0.6cm]{{geometry}}
\usepackage{{amsmath,amssymb}}
\usepackage[table]{{xcolor}}
\usepackage{{graphicx,float,array,booktabs,longtable,tabularx,enumitem,caption,lastpage,fancyhdr,titlesec,pifont}}
\usepackage[hidelinks]{{hyperref}}
\definecolor{{verde}}{{HTML}}{{08FE75}}
\definecolor{{verdeosc}}{{HTML}}{{05B957}}
\definecolor{{verdeclaro}}{{HTML}}{{E9FFF2}}
\definecolor{{rojo}}{{HTML}}{{C0392B}}
\definecolor{{rojoclaro}}{{HTML}}{{FDECEA}}
\definecolor{{naranja}}{{HTML}}{{B9770E}}
\definecolor{{gris}}{{HTML}}{{666666}}
\definecolor{{grisclaro}}{{HTML}}{{F2F2F2}}
\newcommand{{\ok}}{{\textcolor{{verdeosc}}{{\ding{{51}}}}}}
\newcommand{{\mal}}{{\textcolor{{rojo}}{{\ding{{55}}}}}}
\newcommand{{\aviso}}{{\textcolor{{naranja}}{{\textbf{{!}}}}}}
\newcommand{{\info}}{{\textcolor{{gris}}{{\textit{{i}}}}}}
\newcommand{{\cumple}}{{\colorbox{{verde}}{{\textbf{{CUMPLE}}}}}}
\newcommand{{\nocumple}}{{\colorbox{{rojo}}{{\textcolor{{white}}{{\textbf{{NO CUMPLE}}}}}}}}
\newenvironment{{calculo}}{{\par\smallskip\noindent\begin{{minipage}}{{\linewidth}}\leftskip=1.2em\small\raggedright}}{{\end{{minipage}}\par\smallskip}}
\setlength{{\parindent}}{{0pt}}
\setlength{{\parskip}}{{4pt}}
\captionsetup{{font=small,labelfont=bf}}
\renewcommand{{\arraystretch}}{{1.15}}
\titleformat{{\section}}{{\large\bfseries}}{{\colorbox{{verde}}{{\makebox[1.6em]{{\thesection}}}}}}{{0.6em}}{{}}
\titleformat{{\subsection}}{{\normalsize\bfseries}}{{\thesubsection}}{{0.6em}}{{}}
\titlespacing*{{\section}}{{0pt}}{{14pt}}{{6pt}}
\titlespacing*{{\subsection}}{{0pt}}{{10pt}}{{4pt}}
\pagestyle{{fancy}}
\fancyhf{{}}
\fancyhead[L]{{\includegraphics[height=0.85cm]{{logo_cota_cero.png}}}}
\fancyhead[R]{{\small\textbf{{{tx(titulo_doc)}}}\\\footnotesize Estabilidad de taludes{(' - ' + tx(nombre)) if nombre else ''}}}
\renewcommand{{\headrulewidth}}{{0pt}}
\renewcommand{{\headrule}}{{{{\color{{verde}}\hrule height 1.6pt}}}}
\fancyfoot[L]{{\footnotesize\color{{gris}} © {date.today().year} {EMPRESA}. Todos los derechos reservados.}}
\fancyfoot[R]{{\footnotesize\color{{gris}} Página \thepage\ de \pageref*{{LastPage}}}}
\hypersetup{{pdftitle={{{tx(titulo_doc)} - Estabilidad de taludes}},pdfauthor={{{EMPRESA}}}}}
"""


# --------------------------------------------------------------------------------------------- portada
def _norma_nombre(codigo: str) -> str:
    from .motor.normas import NORMAS
    return NORMAS[codigo].nombre if codigo in NORMAS else codigo


def texto_condicion(condicion: str) -> str:
    return "permanente (larga duración)" if condicion == "permanente" else "temporal (corta duración)"


def portada(proyecto: Proyecto, resultado: ResultadoCalculo, titulo_doc: str) -> str:
    d = proyecto.datos
    fecha = d.get("fecha", "").strip() or date.today().strftime("%d/%m/%Y")
    cumple, fallas = veredicto(resultado)
    modo = "búsqueda del círculo crítico" if resultado.modo == "busqueda" else "círculo definido"
    filas_p = [("Proyecto", d.get("proyecto", "")), ("Ubicación", d.get("ubicacion", "")),
               ("Cliente", d.get("cliente", "")), ("Código", d.get("codigo", "")),
               ("Norma", _norma_nombre(resultado.norma)),
               ("Condición", texto_condicion(resultado.condicion)),
               ("Métodos", f"Fellenius y Bishop simplificado, {modo}"),
               ("Memoria Nº", d.get("numero_memoria", "")), ("Plano de referencia", d.get("plano", ""))]
    tab = "\n".join(rf"\textbf{{{tx(a)}}} & {tx(b) or '-'} \\" for a, b in filas_p)
    calc = tx(" ".join(x for x in (d.get("titulo_calculista", ""), d.get("calculista", "")) if x)) or "-"
    banner = ""
    if not cumple:
        banner = (r"\vspace{6mm}\noindent\colorbox{rojo}{\parbox{\dimexpr\linewidth-2\fboxsep}{\color{white}"
                  r"\textbf{ATENCIÓN: el talud NO CUMPLE uno o más requisitos.} "
                  rf"Ver la sección 6 ({len(fallas)} observación(es)). Esta memoria no debe presentarse "
                  r"sin corregir el diseño.}}")
    return rf"""\begin{{titlepage}}
\thispagestyle{{empty}}
\noindent\includegraphics[width=8.5cm]{{logo_cota_cero.png}}\par
\vspace{{1.8cm}}
{{\color{{verde}}\rule{{\linewidth}}{{4pt}}}}\par\vspace{{4mm}}
{{\Huge\bfseries MEMORIA DE CÁLCULO}}\par\vspace{{3mm}}
{{\Large Análisis de estabilidad de taludes}}\par\vspace{{2mm}}
{{\Large\bfseries {tx(d.get('proyecto', '') or 'Talud')}}}\par\vspace{{4mm}}
{{\color{{verde}}\rule{{\linewidth}}{{1.5pt}}}}\par\vspace{{8mm}}
\begin{{tabularx}}{{\linewidth}}{{@{{}}>{{\raggedright}}p{{4.2cm}}X@{{}}}}
{tab}
\end{{tabularx}}
{banner}
\vfill
\begin{{tabularx}}{{\linewidth}}{{@{{}}X X@{{}}}}
\textbf{{Elaborado por:}} & \textbf{{Revisado por:}} \\
{calc} & {tx(d.get('revisor', '')) or '-'} \\
{('Registro: ' + tx(d.get('registro', ''))) if d.get('registro', '').strip() else ''} & \\
\end{{tabularx}}
\vspace{{6mm}}
\begin{{center}}\small
\begin{{tabular}}{{cccl}}
\toprule
\textbf{{Rev.}} & \textbf{{Fecha}} & \textbf{{Elaboró}} & \textbf{{Descripción}} \\
\midrule
{tx(d.get('revision', '').strip() or '0')} & {tx(fecha)} & {tx(d.get('calculista', '')) or '-'} & Emisión para revisión \\
\bottomrule
\end{{tabular}}
\end{{center}}
{{\color{{verde}}\rule{{\linewidth}}{{4pt}}}}\par
{{\footnotesize\color{{gris}} © {date.today().year} {EMPRESA}. Todos los derechos reservados. Prohibida su reproducción
sin autorización escrita. Generado con el programa {tx(version.PROGRAMA)}.}}
\end{{titlepage}}
"""


# --------------------------------------------------------------------------------------------- compilación
CACHE_INCLUIDA = Path(__file__).parent / "tectonic_cache"      # caché de paquetes LaTeX incluida en el instalador


def buscar_tectonic() -> str | None:
    """Orden: variable TECTONIC, copia propia del programa (bin/), PATH y carpeta de desarrollo."""
    candidatos = [os.environ.get("TECTONIC", ""), str(Path(__file__).parent / "bin" / "tectonic.exe"),
                  shutil.which("tectonic") or "", str(Path.home() / "tools" / "tectonic" / "tectonic.exe")]
    return next((c for c in candidatos if c and os.path.exists(c)), None)


def entorno_tectonic() -> dict[str, str]:
    r"""Entorno para Tectonic. En el programa instalado, la caché incluida (solo lectura en Program Files) se copia
    una vez a %LOCALAPPDATA%\ZeroSlope\tectonic y Tectonic la usa desde ahí: la memoria compila sin internet."""
    env = dict(os.environ)
    if rutas.empaquetado() and CACHE_INCLUIDA.exists():
        destino = rutas.datos_usuario() / "tectonic"
        marca = destino / "zeroslope_version.txt"
        if not marca.exists() or marca.read_text(encoding="utf-8").strip() != version.VERSION:
            shutil.copytree(CACHE_INCLUIDA, destino, dirs_exist_ok=True)
            marca.write_text(version.VERSION, encoding="utf-8")
        env["TECTONIC_CACHE_DIR"] = str(destino)
    return env


def opciones_tectonic() -> list[str]:
    """En el programa instalado, solo la caché local (-C): nunca intenta descargar."""
    return ["-C"] if rutas.empaquetado() else []
