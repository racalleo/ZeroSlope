"""Memoria de cálculo del análisis de estabilidad en LaTeX (compilada a PDF con Tectonic). Sin Qt.

Contenido (diseño aprobado, sección 10):
  Portada - Índice - 1 Información general - 2 Datos de diseño - 3 Sismo y criterios de la norma - 4 Análisis -
  5 Resultados - 6 Resumen y conclusiones - Anexos (notación y referencias).

La memoria no recalcula nada: usa el `ResultadoCalculo` que ya tiene el programa (y el `Proyecto` para los datos
de entrada). Las figuras las genera la interfaz (gui/figuras.py) y se pasan como rutas a archivos PNG.
Fórmulas: docs/bases_de_calculo.md, secciones 2 a 6. Se copia y adapta la memoria de ZeroBeam.
Identidad: PDF sobrios en gris, negro y blanco con el logo monocromático del programa; separadores con guion, nunca punto medio.
"""

from __future__ import annotations

import base64
import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from . import perfil as _perfil, rutas, unidades, version
from .calculo import CONDICIONES, METODOS, ResultadoCalculo
from .motor.analisis import NOMBRES_CORTOS, RIGUROSOS
from .formato import estado_texto, fs_texto, kh_texto, margen_texto, num, num_corto
from .perfil import PerfilEmpresa
from .proyecto import Proyecto

RECURSOS = Path(__file__).parent / "gui" / "recursos"
EMPRESA = version.EMPRESA
NOMBRE_CONDICION = dict(CONDICIONES)
NOMBRE_METODO = dict(METODOS)


def _lista(nombres) -> str:
    """'A', 'A y B', 'A, B y C'."""
    nombres = list(nombres)
    if len(nombres) <= 1:
        return "".join(nombres)
    return ", ".join(nombres[:-1]) + " y " + nombres[-1]


def nombres_calculados(resultado: ResultadoCalculo) -> str:
    """Los métodos que se calcularon, en texto: solo esos se mencionan en la memoria."""
    return _lista(n for _, n in resultado.nombres_metodos)


def _tiene(resultado: ResultadoCalculo, *claves: str) -> bool:
    return any(c in resultado.metodos for c in claves)
NIVELES = ("completo", "resumido")


@dataclass
class OpcionesMemoria:
    """Qué lleva la memoria. `completo`: fórmulas, sustituciones y tabla de dovelas completa; `resumido`: tablas y
    totales."""

    nivel: str = "completo"
    incluir_mapa: bool = True
    incluir_dovelas: bool = True
    papel: str | None = None              # None = el del perfil de empresa ("A4" o "Carta")
    incluir_listas: bool = True           # lista de figuras y de tablas
    incluir_limitaciones: bool = True
    incluir_adjuntos: bool = True

    def __post_init__(self) -> None:
        if self.nivel not in NIVELES:
            raise ValueError(f"el nivel de la memoria debe ser 'completo' o 'resumido' (se recibió {self.nivel!r})")
        if self.papel is not None and self.papel not in _perfil.PAPELES:
            raise ValueError(f"el papel debe ser 'A4' o 'Carta' (se recibió {self.papel!r})")

    @property
    def completo(self) -> bool:
        return self.nivel == "completo"


@dataclass
class Logos:
    """Nombres (dentro de la carpeta `<nombre>_archivos`) de las imágenes que usa el documento."""

    empresa: str | None = None
    cliente: str | None = None
    adjuntos: list[tuple[str, str]] = field(default_factory=list)      # (archivo, título)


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


def parrafos(texto: str) -> str:
    """Texto libre del usuario -> LaTeX escapado: las líneas en blanco separan párrafos, un salto simple es un
    salto de línea y las líneas que empiezan con "- " forman una lista."""
    bloques: list[str] = []
    for bloque in re.split(r"\n\s*\n", str(texto or "").strip()):
        lineas = [ln.rstrip() for ln in bloque.splitlines() if ln.strip()]
        if not lineas:
            continue
        salida: list[str] = []
        texto_acum: list[str] = []
        items: list[str] = []

        def cerrar_texto():
            if texto_acum:
                salida.append(r" \\ ".join(texto_acum))
                texto_acum.clear()

        def cerrar_items():
            if items:
                salida.append(r"\begin{itemize}[itemsep=1pt,topsep=2pt]" + "".join(rf"\item {i}" + "\n" for i in items)
                              + r"\end{itemize}")
                items.clear()

        for ln in lineas:
            if ln.lstrip().startswith("- "):
                cerrar_texto()
                items.append(tx(ln.lstrip()[2:].strip()))
            else:
                cerrar_items()
                texto_acum.append(tx(ln.strip()))
        cerrar_texto()
        cerrar_items()
        bloques.append("\n".join(salida))
    return "\n\n".join(bloques)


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
    lin += [rf"\begin{{tabular}}{{{spec}}}", r"\toprule", r"\rowcolor{acentoclaro}" + _cabecera(columnas), r"\midrule"]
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
    cab = r"\rowcolor{acentoclaro}" + _cabecera(columnas)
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
    """Estado global (True = CUMPLE) y la lista de incumplimientos. Exige que cumplan los métodos calculados en las dos
    condiciones; un método sin resultado cuenta como incumplimiento (no se puede afirmar que cumple)."""
    fallas: list[str] = []
    for cond_clave, cond_nombre in CONDICIONES:
        cond = resultado.condicion_de(cond_clave)
        for met_clave, met_nombre in cond.nombres_metodos:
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


def _perfil_o_defecto(perfil: PerfilEmpresa | None) -> PerfilEmpresa:
    return perfil if perfil is not None else PerfilEmpresa()


def _papel(perfil: PerfilEmpresa, papel: str | None) -> str:
    return papel if papel in _perfil.PAPELES else perfil.papel


def _opcion_papel(papel: str) -> str:
    return "letterpaper" if papel == "Carta" else "a4paper"


def _logo(nombre: str | None, ajuste: str) -> str:
    return rf"\includegraphics[{ajuste}]{{{nombre}}}" if nombre else ""


def _pie_texto(perfil: PerfilEmpresa, proyecto: Proyecto) -> str:
    return _perfil.pie_formateado(perfil, proyecto.datos).strip()


def preambulo(proyecto: Proyecto, titulo_doc: str, perfil: PerfilEmpresa | None = None, logos: Logos | None = None,
              papel: str | None = None) -> str:
    perfil = _perfil_o_defecto(perfil)
    logos = logos or Logos()
    opcion = _opcion_papel(_papel(perfil, papel))
    acento = perfil.color_acento.lstrip("#").upper()
    nombre = proyecto.datos.get("proyecto", "").strip()
    if logos.empresa:
        cab_izq = _logo(logos.empresa, "height=0.85cm")
    else:
        cab_izq = rf"\textbf{{{tx(perfil.nombre)}}}" if perfil.nombre.strip() else ""
    pie = _pie_texto(perfil, proyecto)
    lineas_pie = []
    if pie:
        lineas_pie.append(rf"\footnotesize\color{{gris}} {tx(pie)}")
    if perfil.mostrar_zeroslope:
        lineas_pie.append(rf"\scriptsize\color{{gris}} Calculado con {tx(version.PRODUCTO)} {tx(version.VERSION)}")
    pie_izq = r" \\ ".join(lineas_pie)
    margenes = "top=2.6cm,bottom=2.3cm,left=2.2cm,right=2.0cm,headheight=1.3cm,headsep=0.6cm"
    return rf"""\documentclass[11pt,{opcion}]{{article}}
\usepackage{{fontspec}}
\setmainfont{{texgyreheros}}[Extension=.otf,UprightFont=*-regular,BoldFont=*-bold,ItalicFont=*-italic,BoldItalicFont=*-bolditalic,Scale=0.92]
\usepackage[spanish,es-tabla,es-noshorthands]{{babel}}
\usepackage[{opcion},{margenes}]{{geometry}}
\usepackage{{amsmath,amssymb}}
\usepackage[table]{{xcolor}}
\usepackage{{graphicx,float,array,booktabs,longtable,tabularx,enumitem,caption,lastpage,fancyhdr,titlesec,pifont}}
\usepackage[hidelinks]{{hyperref}}
\definecolor{{acento}}{{HTML}}{{{acento}}}
\colorlet{{acentoclaro}}{{acento!10!white}}
\definecolor{{negroestado}}{{HTML}}{{222222}}
\definecolor{{rojo}}{{HTML}}{{8B2E2E}}
\definecolor{{gris}}{{HTML}}{{666666}}
\definecolor{{grislinea}}{{HTML}}{{999999}}
\definecolor{{grisclaro}}{{HTML}}{{F2F2F2}}
\definecolor{{grismedio}}{{HTML}}{{E6E6E6}}
\newcommand{{\ok}}{{\textcolor{{acento}}{{\ding{{51}}}}}}
\newcommand{{\mal}}{{\textcolor{{acento}}{{\textbf{{\ding{{55}}}}}}}}
\newcommand{{\aviso}}{{\textcolor{{acento}}{{\textbf{{!}}}}}}
\newcommand{{\info}}{{\textcolor{{gris}}{{\textit{{i}}}}}}
\newcommand{{\cumple}}{{\colorbox{{negroestado}}{{\textcolor{{white}}{{\textbf{{\ding{{51}}\ CUMPLE}}}}}}}}
\newcommand{{\nocumple}}{{{{\setlength{{\fboxrule}}{{1.4pt}}\fcolorbox{{black}}{{white}}{{\textbf{{\ding{{55}}\ \textcolor{{rojo}}{{NO CUMPLE}}}}}}}}}}
\newcommand{{\inestable}}{{{{\setlength{{\fboxrule}}{{1.4pt}}\fcolorbox{{black}}{{white}}{{\textbf{{\ding{{55}}\ INESTABLE}}}}}}}}
% Paginas horizontales de verdad (no giradas): se cambia el tamano de la pagina PDF y se rehace la caja de texto
\newenvironment{{apaisado}}{{\clearpage
  \global\pdfpagewidth=\paperheight \global\pdfpageheight=\paperwidth
  \newgeometry{{layoutwidth=\paperheight,layoutheight=\paperwidth,{margenes}}}\setlength{{\headwidth}}{{\textwidth}}}}
 {{\clearpage
  \global\pdfpagewidth=\paperwidth \global\pdfpageheight=\paperheight
  \restoregeometry\setlength{{\headwidth}}{{\textwidth}}}}
\newenvironment{{calculo}}{{\par\smallskip\noindent\begin{{minipage}}{{\linewidth}}\leftskip=1.2em\small\raggedright}}{{\end{{minipage}}\par\smallskip}}
\setlength{{\parindent}}{{0pt}}
\setlength{{\parskip}}{{4pt}}
\captionsetup{{font=small,labelfont=bf}}
\renewcommand{{\arraystretch}}{{1.15}}
\arrayrulecolor{{acento}}
\titleformat{{\section}}{{\large\bfseries}}{{\colorbox{{acento}}{{\makebox[1.6em]{{\color{{white}}\thesection}}}}}}{{0.6em}}{{}}
\titleformat{{\subsection}}{{\normalsize\bfseries}}{{\thesubsection}}{{0.6em}}{{}}
\titleformat{{\paragraph}}[block]{{\normalsize\bfseries}}{{}}{{0pt}}{{}}
\titlespacing*{{\paragraph}}{{0pt}}{{8pt}}{{3pt}}
\titlespacing*{{\section}}{{0pt}}{{14pt}}{{6pt}}
\titlespacing*{{\subsection}}{{0pt}}{{10pt}}{{4pt}}
\pagestyle{{fancy}}
\fancyhf{{}}
\fancyhead[L]{{{cab_izq}}}
\fancyhead[R]{{\small\textbf{{{tx(titulo_doc)}}}\\\footnotesize Estabilidad de taludes{(' - ' + tx(nombre)) if nombre else ''}}}
\renewcommand{{\headrulewidth}}{{0.5pt}}
\renewcommand{{\headrule}}{{{{\color{{grislinea}}\hrule height 0.5pt}}}}
\fancyfoot[L]{{{pie_izq}}}
\fancyfoot[R]{{\footnotesize\color{{gris}} Página \thepage\ de \pageref*{{LastPage}}}}
\hypersetup{{pdftitle={{{tx(titulo_doc)} - Estabilidad de taludes}},pdfauthor={{{tx(perfil.nombre)}}}}}
"""


# --------------------------------------------------------------------------------------------- portada
def _norma_nombre(codigo: str) -> str:
    from .motor.normas import NORMAS
    return NORMAS[codigo].nombre if codigo in NORMAS else codigo


def texto_condicion(condicion: str) -> str:
    return "permanente (larga duración)" if condicion == "permanente" else "temporal (corta duración)"


def _encabezado_portada(perfil: PerfilEmpresa, logos: Logos) -> str:
    """Logo (o nombre) de la empresa arriba a la izquierda, logo del cliente a la derecha y datos de la empresa."""
    izq = _logo(logos.empresa, "width=8cm,height=2.6cm,keepaspectratio")
    datos = [tx(t) for t in (perfil.direccion, perfil.telefono, perfil.correo, perfil.web) if t.strip()]
    if izq:
        if perfil.nombre.strip():
            datos.insert(0, rf"\textbf{{{tx(perfil.nombre)}}}")
    elif perfil.nombre.strip():
        izq = rf"{{\Large\bfseries {tx(perfil.nombre)}}}"
    der = _logo(logos.cliente, "width=4.5cm,height=2.5cm,keepaspectratio")
    if not (izq or der or datos):
        return ""
    filas = [rf"{izq} & {der} \\"]
    if datos:
        filas.append(r"{\footnotesize\color{gris}\begin{tabular}[t]{@{}l@{}}" + r" \\ ".join(datos)
                     + r"\end{tabular}} & \\")
    return (r"\noindent\begin{tabularx}{\linewidth}{@{}X r@{}}" + "\n" + "\n".join(filas)
            + "\n" + r"\end{tabularx}" + "\n" + r"\vspace{0.5cm}")


def _firmas(proyecto: Proyecto) -> str:
    d = proyecto.datos
    calc = " ".join(x for x in (d.get("titulo_calculista", ""), d.get("calculista", "")) if x)
    reg = d.get("registro", "").strip()
    elaboro = tx(calc) or "-"
    if reg:
        elaboro += rf" \newline Registro: {tx(reg)}"
    return (r"\noindent\begin{tabularx}{\linewidth}{@{}X@{\hspace{1cm}}X@{\hspace{1cm}}X@{}}" + "\n"
            r"\rule{\linewidth}{0.4pt} & \rule{\linewidth}{0.4pt} & \rule{\linewidth}{0.4pt} \\" + "\n"
            r"\textbf{Elaborado por:} & \textbf{Revisado por:} & \textbf{Aprobado por:} \\" + "\n"
            rf"\small {elaboro} & \small {tx(d.get('revisor', '')) or '-'} & \small - \\" + "\n"
            r"\end{tabularx}")


def _tabla_revisiones(proyecto: Proyecto, fecha: str) -> str:
    d = proyecto.datos
    filas = proyecto.memoria.get("revisiones") or [
        {"rev": d.get("revision", "").strip() or "0", "fecha": fecha, "elaboro": d.get("calculista", ""),
         "descripcion": "Emisión para revisión"}]
    cuerpo = "\n".join(rf"{tx(f['rev']) or '-'} & {tx(f['fecha']) or '-'} & {tx(f['elaboro']) or '-'} & "
                       rf"{tx(f['descripcion']) or '-'} \\" for f in filas)
    return (r"\begin{center}\small" + "\n" + r"\begin{tabular}{cccl}" + "\n" + r"\toprule" + "\n"
            + r"\rowcolor{acentoclaro}\textbf{Rev.} & \textbf{Fecha} & \textbf{Elaboró} & \textbf{Descripción} \\" + "\n"
            + r"\midrule" + "\n" + cuerpo + "\n" + r"\bottomrule" + "\n" + r"\end{tabular}" + "\n" + r"\end{center}")


def portada(proyecto: Proyecto, resultado: ResultadoCalculo, titulo_doc: str, perfil: PerfilEmpresa | None = None,
            logos: Logos | None = None) -> str:
    perfil = _perfil_o_defecto(perfil)
    logos = logos or Logos()
    d = proyecto.datos
    fecha = d.get("fecha", "").strip() or date.today().strftime("%d/%m/%Y")
    cumple, fallas = veredicto(resultado)
    modo = "búsqueda del círculo crítico" if resultado.modo == "busqueda" else "círculo definido"
    filas_p = [("Proyecto", d.get("proyecto", "")), ("Ubicación", d.get("ubicacion", "")),
               ("Cliente", d.get("cliente", "")), ("Código", d.get("codigo", "")),
               ("Norma", _norma_nombre(resultado.norma)),
               ("Condición", texto_condicion(resultado.condicion)),
               ("Métodos", f"{nombres_calculados(resultado)}, {modo}"),
               ("Memoria Nº", d.get("numero_memoria", "")), ("Plano de referencia", d.get("plano", ""))]
    tab = "\n".join(rf"\textbf{{{tx(a)}}} & {tx(b) or '-'} \\" for a, b in filas_p)
    banner = ""
    if not cumple:
        banner = (r"\vspace{3mm}\noindent\colorbox{rojo}{\parbox{\dimexpr\linewidth-2\fboxsep}{\color{white}"
                  r"\textbf{ATENCIÓN: el talud NO CUMPLE uno o más requisitos.} "
                  rf"Ver la sección \ref{{sec:resumen}} ({len(fallas)} observación(es)). Esta memoria no debe presentarse "
                  r"sin corregir el diseño.}}")
    return rf"""\begin{{titlepage}}
\thispagestyle{{empty}}
{_encabezado_portada(perfil, logos)}
{{\color{{acento}}\rule{{\linewidth}}{{3pt}}}}\par\vspace{{4mm}}
{{\Huge\bfseries MEMORIA DE CÁLCULO}}\par\vspace{{3mm}}
{{\Large Análisis de estabilidad de taludes}}\par\vspace{{2mm}}
{{\Large\bfseries {tx(d.get('proyecto', '') or 'Talud')}}}\par\vspace{{4mm}}
{{\color{{grislinea}}\rule{{\linewidth}}{{1pt}}}}\par\vspace{{4mm}}
\begin{{tabularx}}{{\linewidth}}{{@{{}}>{{\raggedright}}p{{4.2cm}}X@{{}}}}
{tab}
\end{{tabularx}}
{banner}
\vfill
{_firmas(proyecto)}
\vspace{{3mm}}
{_tabla_revisiones(proyecto, fecha)}
{{\color{{acento}}\rule{{\linewidth}}{{3pt}}}}\par
\end{{titlepage}}
"""


# --------------------------------------------------------------------------------------------- ayudas de formato
def dato(v: float) -> str:
    """Dato de entrada: hasta 3 decimales y al menos 2 (1.8 -> 1.80, 0.125 -> 0.125)."""
    t = num_corto(v, 3)
    if "." not in t:
        return t + ".00"
    return t + "0" * (2 - len(t.split(".")[1]))


def formula(s: str) -> str:
    """Fórmula o símbolo de las normas (en texto plano) a LaTeX, con kh, kv, a_max y K_ST con subíndice."""
    return sub(re.sub(r"\bk([hv])\b", r"k_\1", str(s)))


def _cita_texto(cita) -> str:
    return "Dato del usuario" if cita is None else f"{cita.norma}, {cita.referencia}"


def _si_no(v: bool) -> str:
    return "sí" if v else "no"


def _y(valor: float) -> str:
    return num(valor, 3)


def _e(magnitud: str, sis: str) -> str:
    """Etiqueta LaTeX de la unidad de una magnitud en el sistema del proyecto."""
    return unidades.etiqueta(magnitud, sis, latex=True)


def _nu(valor: float, magnitud: str, sis: str) -> str:
    """Resultado (valor interno) convertido al sistema y con sus decimales."""
    return num(unidades.convertir(valor, magnitud, sis), unidades.decimales(magnitud, sis))


def _du(valor: float, magnitud: str, sis: str) -> str:
    """Dato de entrada (valor interno) convertido al sistema."""
    return dato(unidades.convertir(valor, magnitud, sis))


# --------------------------------------------------------------------------------------------- 1 información general
_HIPOTESIS = r"""\begin{itemize}[itemsep=1pt]
\item Equilibrio límite con superficie de falla circular de centro $(x_c, y_c)$ y radio $R$, en dos dimensiones y por
metro de profundidad.
\item Criterio de Mohr-Coulomb en esfuerzos efectivos: $\tau = c' + (\sigma - u)\tan\phi'$.
\item El factor de seguridad es constante a lo largo de la superficie.
\end{itemize}"""

_MOMENTOS = (r"En Fellenius y Bishop el FS resulta del equilibrio de momentos respecto al centro del círculo: "
             r"$FS = M_{\mathrm{resistente}} / M_{\mathrm{actuante}}$.")

_DOVELA = r"""La masa deslizante se divide en dovelas verticales. Para cada dovela $i$:
\begin{align*}
\Delta l_i &= \frac{b_i}{\cos\alpha_i}, & W_i &= \sum A\,\gamma, & u_i &= \gamma_w\,h_{w,i}, &
\sin\alpha_i &= \frac{x_i}{R}
\end{align*}
donde $b_i$ es el ancho, $\alpha_i$ la inclinación de la base (positiva si la base sube hacia la cresta y negativa del
lado del pie), $\Delta l_i$ la longitud de la base, $W_i$ el peso (con $\gamma_{\mathrm{nat}}$ sobre el nivel
freático y $\gamma_{\mathrm{sat}}$ bajo él), $h_{w,i}$ el promedio de las alturas de agua en los bordes izquierdo y
derecho de la base y $x_i$ la distancia horizontal del centro de la dovela al centro del círculo."""

_FELLENIUS = {
    "clasica": r"""\[
FS = \frac{\sum\left[c'\,\Delta l + \left(W'\cos\alpha - u\,\Delta l\right)\tan\phi'\right]}
{\sum W'\sin\alpha + \sum k_h\,W\,d\,/\,R}
\]""",
    "hvorslev": r"""\[
FS = \frac{\sum\left[c'\,\Delta l + \left(W'\cos\alpha - u\,\Delta l\cos^{2}\alpha\right)\tan\phi'\right]}
{\sum W'\sin\alpha + \sum k_h\,W\,d\,/\,R}
\]""",
}

_JANBU = r"""\[
F = \frac{\displaystyle\sum S_i\cos\alpha_i}{\sum N_i\sin\alpha_i + \sum k_h\,W_i}, \qquad
S_i = c'\,\Delta l_i + \left(N_i - u_i\,\Delta l_i\right)\tan\phi', \qquad
N_i = \frac{W'_i - \left(c'\,\Delta l_i - u_i\,\Delta l_i\tan\phi'\right)\sin\alpha_i / F}{m_\alpha}
\]
\[
FS = f_0\,F, \qquad f_0 = 1 + b_1\left[\frac{d}{L} - 1.4\left(\frac{d}{L}\right)^{2}\right]
\]"""

_GLE = r"""\begin{align*}
N_i &= \frac{W'_i + X_{i-1} - X_i - \left(c'\,\Delta l_i - u_i\,\Delta l_i\tan\phi'\right)\sin\alpha_i / F}{m_\alpha},
\qquad X_i = \lambda\,f(x_i)\,E_i, \\
E_i &= E_{i-1} + N_i\sin\alpha_i - \frac{S_i}{F}\cos\alpha_i + k_h\,W_i, \qquad
S_i = c'\,\Delta l_i + \left(N_i - u_i\,\Delta l_i\right)\tan\phi'
\end{align*}
\[
F_m = \frac{\sum S_i}{\sum W'_i\sin\alpha_i + \sum k_h\,W_i\,d_i / R}, \qquad
F_f = \frac{\sum S_i\cos\alpha_i}{\sum N_i\sin\alpha_i + \sum k_h\,W_i}
\]"""

_BISHOP = r"""\[
FS = \frac{\displaystyle\sum \frac{c'\,b + \left(W' - u\,b\right)\tan\phi'}{m_\alpha}}
{\sum W'\sin\alpha + \sum k_h\,W\,d\,/\,R}, \qquad
m_\alpha = \cos\alpha + \frac{\sin\alpha\,\tan\phi'}{FS}
\]"""


def _criterios(proyecto: Proyecto, resultado: ResultadoCalculo) -> list[str]:
    """Criterios del programa que la memoria dice siempre, expresamente."""
    kv = resultado.pseudoestatico.kv
    variante = ("clásica, con la presión de poros $u\\,\\Delta l$" if resultado.variante == "clasica"
                else "de Hvorslev, con la presión de poros $u\\,\\Delta l\\cos^{2}\\alpha$")
    usados = []
    if "fellenius" in resultado.metodos:
        usados.append(f"Variante de Fellenius usada: {variante}.")
    if "bishop" in resultado.metodos:
        usados.append("Bishop simplificado usa $b = \\Delta l\\cos\\alpha$.")
    if _tiene(resultado, *RIGUROSOS):
        riguroso = _lista(n for c, n in resultado.nombres_metodos if c in RIGUROSOS)
        usados.append(f"{riguroso}: usan $b = \\Delta l\\cos\\alpha$ y ordenan las dovelas de la cabeza al pie; si no "
                      "convergen o algún $m_\\alpha \\leq 0$, no informan un FS.")
    items = [
        "Las cargas externas se toman de servicio, sin mayorar (factor 1.0 salvo que el usuario haya indicado otro, "
        "como se ve en las tablas de cargas), y no reciben fuerza sísmica. Se suman al peso de las dovelas que cargan "
        f"($W' = W(1 - k_v) + Q$); la carga puntual se reparte entre las dos dovelas vecinas de modo que su momento "
        "sea exacto.",
        " ".join(usados),
        "Si el nivel freático queda por encima del terreno, se recorta a la superficie (aviso "
        + tx("agua_sobre_terreno") + "): no se considera el peso ni el empuje del agua embalsada y el FS puede "
        "diferir del de otros programas.",
        "El ángulo $\\alpha$ de la base de cada dovela es el de la cuerda del arco; las áreas se calculan de forma "
        "exacta por tramos lineales. Cada dovela toma $c'$ y $\\phi'$ del estrato donde cae su base (si cae sobre un "
        "contacto, el del estrato de arriba).",
        "La condición estática se calcula sin sismo ($k_h = 0$, $k_v = 0$) y la pseudo-estática con el $k_h$ de la "
        "norma y el $k_v$ indicado. Cada condición tiene su propia búsqueda del círculo crítico, y el crítico se "
        "informa por separado para cada método.",
        "Un FS mayor o igual que 100 se informa como «" + tx("> 100 (sin mecanismo de falla)") + "».",
    ]
    if resultado.norma == "CE.020":
        items.insert(5, "La norma CE.020 solo indica que el coeficiente sísmico del análisis seudoestático corresponde a "
                        "un sismo de 475 años de periodo de retorno y no da una fórmula para $k_h$: el valor "
                        f"$k_h = {kh_texto(resultado.coeficiente.kh)}$ lo definió el profesional y es criterio del "
                        "ingeniero.")
    elif resultado.norma == "Personalizada":
        items.insert(5, "Con la norma Personalizada, $k_h$ y los factores de seguridad mínimos los definió el usuario; "
                        "no provienen de una norma oficial.")
    if kv > 0:
        items.insert(5, f"Se consideró un coeficiente sísmico vertical $k_v = {num(kv, 3)}$ en la condición "
                        "pseudo-estática: reduce el peso del suelo, $W' = W(1 - k_v) + Q$.")
    else:
        items.insert(5, "No se consideró componente vertical del sismo ($k_v = 0$).")
    return items


def _nombres_del_proyecto(proyecto: Proyecto) -> str:
    return _lista(n for c, n in METODOS if c in proyecto.analisis["metodos"])


def alcance_base(proyecto: Proyecto, resultado: ResultadoCalculo | None = None) -> str:
    """Texto base de "Objeto y alcance" en texto plano (el que la interfaz carga para que el usuario lo edite)."""
    d = proyecto.datos
    nombre = d.get("proyecto", "").strip()
    ubic = d.get("ubicacion", "").strip()
    donde = f" del proyecto {nombre}" if nombre else ""
    donde += f" ({ubic})" if ubic else ""
    modo = ("con búsqueda del círculo crítico" if proyecto.analisis["modo"] == "busqueda"
            else "sobre el círculo definido por el usuario")
    norma = resultado.norma if resultado is not None else proyecto.norma
    nombres = nombres_calculados(resultado) if resultado is not None else _nombres_del_proyecto(proyecto)
    return (f"Esta memoria presenta el análisis de estabilidad del talud{donde} por equilibrio límite, con los métodos "
            f"de {nombres}, {modo}. Se verifica la condición estática y la pseudo-estática "
            f"(sismo representado por un coeficiente horizontal kh) y se compara el factor de seguridad FS de cada "
            f"método con el mínimo de la norma {norma}.")


def sec_general(proyecto: Proyecto, resultado: ResultadoCalculo, opciones: OpcionesMemoria | None = None) -> str:
    opciones = opciones or OpcionesMemoria()
    sis = proyecto.unidades
    d = proyecto.datos
    nombre = d.get("proyecto", "").strip()
    ubic = d.get("ubicacion", "").strip()
    donde = f" del proyecto {tx(nombre)}" if nombre else ""
    donde += f" ({tx(ubic)})" if ubic else ""
    modo = ("con búsqueda del círculo crítico" if resultado.modo == "busqueda"
            else "sobre el círculo definido por el usuario")
    alcance = proyecto.memoria.get("alcance")
    out = [r"\section{Información general}", r"\subsection{Objeto y alcance}",
           parrafos(alcance) if alcance is not None else
           f"Esta memoria presenta el análisis de estabilidad del talud{donde} por equilibrio límite, con los métodos "
           f"de {tx(nombres_calculados(resultado))}, {modo}. Se verifica la condición estática y la pseudo-estática "
           f"(sismo representado por un coeficiente horizontal $k_h$) y se compara el factor de seguridad FS de cada "
           f"método con el mínimo de la norma {tx(resultado.norma)}.",
           r"\subsection{Norma y condición}",
           r"\begin{itemize}[itemsep=1pt]",
           rf"\item Norma: {tx(_norma_nombre(resultado.norma))}.",
           rf"\item Condición de diseño: {tx(texto_condicion(resultado.condicion))}.",
           r"\end{itemize}",
           r"\subsection{Unidades y convenciones}",
           rf"Sistema {unidades.texto_sistema(sis)}: longitudes en m, fuerzas en {sis} por metro de profundidad "
           rf"(análisis plano), pesos unitarios en {_e('peso_unitario', sis)}, esfuerzos y presiones en "
           rf"{_e('presion', sis)} y ángulos en grados. El peso unitario del agua es "
           rf"$\gamma_w = {_du(resultado.modelo.gamma_w, 'peso_unitario', sis)}$ {_e('peso_unitario', sis)}. "
           r"Los ángulos $\alpha$ son positivos cuando la "
           r"base de la dovela sube hacia la cresta.",
           r"\subsection{Metodología}"]
    if opciones.completo:
        out += [_HIPOTESIS, _DOVELA]
        if _tiene(resultado, "fellenius", "bishop"):
            out.append(_MOMENTOS)
        if "fellenius" in resultado.metodos:
            out += [
                r"\paragraph{Fellenius (método ordinario, 1927).} Se desprecian las fuerzas entre dovelas, "
                r"$N'_i = W'_i\cos\alpha_i - u_i\,\Delta l_i$ en la variante clásica. Variante usada en esta memoria:",
                _FELLENIUS[resultado.variante],
                r"con $W' = W(1 - k_v) + Q$, donde $Q$ es la carga externa sobre la dovela, y $d$ el brazo vertical entre "
                r"el centro del círculo y el centroide de la dovela. El método es explícito."]
        if "bishop" in resultado.metodos:
            out += [
                r"\paragraph{Bishop simplificado (1955).} Las fuerzas entre dovelas son horizontales; se plantea el "
                r"equilibrio vertical de cada dovela y el equilibrio global de momentos:",
                _BISHOP,
                r"con $b = \Delta l\cos\alpha$. Es iterativo: se parte del FS de Fellenius y se repite hasta que la "
                r"diferencia entre dos iteraciones sea menor que $10^{-4}$; si no converge, se toma la menor raíz válida "
                r"por barrido y bisección. Si $m_\alpha < 0.2$ el programa avisa de que el resultado es poco fiable. "
                r"Con $\phi' = 0$, Bishop coincide con Fellenius."]
        if "janbu" in resultado.metodos:
            out += [
                r"\paragraph{Janbu corregido (1957).} Satisface el equilibrio de fuerzas horizontales de toda la masa "
                r"y no el de momentos; las fuerzas cortantes entre dovelas se desprecian. El FS simplificado $F$ se "
                r"corrige con el factor $f_0$ de Janbu, que depende de la relación $d/L$ entre la flecha máxima $d$ de "
                r"la superficie de falla y la longitud $L$ de su cuerda, y de $b_1$ (0.69 si solo hay cohesión, 0.31 "
                r"si solo hay fricción y 0.50 en los demás casos, incluidos los suelos estratificados):",
                _JANBU,
                r"El método es iterativo y no incluye el momento de cargas externas."]
        if _tiene(resultado, "spencer", "mp"):
            out += [
                r"\paragraph{" + _lista(t for c, t in (("spencer", "Spencer (1967)"), ("mp", "Morgenstern-Price (1965)"))
                                        if c in resultado.metodos) + r".} Formulación general de equilibrio límite "
                r"(Fredlund y Krahn, 1977): se resuelven dos factores de seguridad, $F_m$ por equilibrio de momentos "
                r"y $F_f$ por equilibrio de fuerzas horizontales. La fuerza cortante entre dovelas es "
                r"$X = \lambda\,f(x)\,E$, con $E$ la fuerza normal entre dovelas. El FS es el valor en que "
                r"$F_m = F_f$ y se obtiene junto con $\lambda$:",
                _GLE]
            if "spencer" in resultado.metodos:
                out.append(r"En Spencer la función es constante, $f(x) = 1$: la inclinación de la resultante entre "
                           r"dovelas es la misma para todas.")
            if "mp" in resultado.metodos:
                out.append(r"En Morgenstern-Price se usa la función de semiseno, $f(x) = \sin(\pi x / L)$, con $x$ "
                           r"medido a lo largo de la masa deslizante (la que Slide2 usa por omisión).")
            out.append(r"Se parte de $\lambda = 0$ (sin fuerzas cortantes entre dovelas). Si "
                       r"aparece tracción entre dovelas o la normal efectiva en la base es negativa, el programa lo "
                       r"avisa; si no converge, no informa un FS.")
        out.append(r"\paragraph{Análisis pseudo-estático.} La fuerza sísmica horizontal de cada dovela es "
                   r"$F_{h,i} = k_h\,W_i$ (Kramer, 1996). En los planteamientos por momentos se suma su momento al "
                   r"denominador y en los de fuerzas, su valor $k_h\,W_i$ a la fuerza actuante. $m_\alpha$ no cambia, "
                   r"porque la fuerza horizontal no entra en el equilibrio vertical.")
    else:
        resumen = []
        if "fellenius" in resultado.metodos:
            resumen.append("Fellenius (método ordinario) desprecia las fuerzas entre dovelas y se calcula de forma explícita.")
        if "bishop" in resultado.metodos:
            resumen.append("Bishop simplificado supone fuerzas entre dovelas horizontales y se resuelve por iteración.")
        if "janbu" in resultado.metodos:
            resumen.append("Janbu corregido satisface el equilibrio de fuerzas horizontales y corrige el resultado con "
                           "el factor $f_0$.")
        if _tiene(resultado, "spencer", "mp"):
            resumen.append("Spencer y Morgenstern-Price satisfacen el equilibrio de fuerzas y de momentos, con una "
                           "relación entre las fuerzas cortante y normal entre dovelas.")
        out.append(" ".join(resumen) + " El sismo entra como una fuerza horizontal $k_h\\,W$ en cada dovela. Las fórmulas "
                   "completas están en la versión completa de la memoria.")
    if resultado.modo == "busqueda":
        out.append(r"\paragraph{Búsqueda del círculo crítico.} Para cada centro $(x_c, y_c)$ de una grilla y cada "
                   r"nivel de tangencia $y_t$ se analiza el círculo de radio $R = y_c - y_t$, tangente a la recta "
                   r"$y = y_t$. Se descartan los círculos que no cortan el terreno de forma válida, los más "
                   r"superficiales que la profundidad mínima y los más livianos que el peso mínimo. El crítico es el "
                   r"de menor FS de cada método y puede refinarse con una rejilla fina de $5 \times 5$ centros y 5 "
                   r"niveles de tangencia a su alrededor.")
    out.append(r"\subsection{Criterios del programa}")
    out.append(r"\begin{itemize}[itemsep=2pt]" + "".join(rf"\item {c}" + "\n" for c in _criterios(proyecto, resultado))
               + r"\end{itemize}")
    return "\n\n".join(x for x in out if x)


# --------------------------------------------------------------------------------------------- 2 datos de diseño
def _tabla_puntos(puntos, titulo: str) -> str:
    filas = [[str(i), _y(x), _y(y)] for i, (x, y) in enumerate(puntos, start=1)]
    return tabla([("N°", "c"), (r"$x$ [m]", "r"), (r"$y$ [m]", "r")], filas, titulo)


def sec_datos(proyecto: Proyecto, resultado: ResultadoCalculo, figs: dict | None = None) -> str:
    figs = figs or {}
    sis = proyecto.unidades
    out = [r"\section{Datos de diseño}", r"\subsection{Geometría}",
           figura(figs.get("modelo"), "Modelo del talud: estratos, nivel freático y cargas.", r"\linewidth"),
           tabla([("Dato", "l"), ("Valor", "r"), ("Unidad", "l")],
                 [["Cota del fondo del modelo", _y(proyecto.y_fondo), "m"],
                  [r"Peso unitario del agua $\gamma_w$", _du(proyecto.gamma_w, "peso_unitario", sis),
                   _e("peso_unitario", sis)],
                  ["Número de estratos", str(len(proyecto.contactos) + 1), "-"]], "Datos generales del modelo"),
           _tabla_puntos(proyecto.superficie, "Superficie del terreno")]
    for k, c in enumerate(proyecto.contactos, start=1):
        out.append(_tabla_puntos(c, f"Contacto {k} (entre los estratos {k} y {k + 1})"))
    if proyecto.nivel_freatico is not None:
        out.append(_tabla_puntos(proyecto.nivel_freatico, "Nivel freático"))
    else:
        out.append("No se definió nivel freático: el terreno se analiza seco.")
    out.append(r"\subsection{Estratos y materiales}")
    filas_e = []
    for e, i in enumerate(proyecto.asignacion, start=1):
        filas_e.append([str(e), tx(proyecto.materiales[i].nombre)])
    out.append(tabla([("Estrato", "c"), ("Material", "l")], filas_e, "Material de cada estrato (el estrato 1 es el "
                                                                       "superior)"))
    filas_m = []
    usados = sorted(set(proyecto.asignacion))
    for i in usados:
        m = proyecto.materiales[i]
        filas_m.append([tx(m.nombre), _du(m.gamma_nat, "peso_unitario", sis), _du(m.gamma_sat, "peso_unitario", sis),
                        _du(m.c, "presion", sis), dato(m.phi)])
    out.append(tabla([("Material", "l"), (rf"$\gamma_{{\mathrm{{nat}}}}$ [{_e('peso_unitario', sis)}]", "r"),
                      (rf"$\gamma_{{\mathrm{{sat}}}}$ [{_e('peso_unitario', sis)}]", "r"),
                      (rf"$c'$ [{_e('presion', sis)}]", "r"),
                      (r"$\phi'$ [$^{\circ}$]", "r")], filas_m, "Parámetros de los materiales",
                     r"$\gamma_{\mathrm{nat}}$ sobre el nivel freático y $\gamma_{\mathrm{sat}}$ bajo él; "
                     "$c'$ y $\\phi'$ efectivos."))
    out.append(r"\subsection{Cargas externas}")
    if not proyecto.cargas_puntuales and not proyecto.cargas_distribuidas:
        out.append("No se consideraron cargas externas.")
    else:
        out.append("Cargas de servicio, verticales hacia abajo. La carga aplicada es el producto de la carga por su "
                   "factor.")
    if proyecto.cargas_puntuales:
        filas = [[str(i), _y(c["x"]), _nu(c["P"], "fuerza", sis), dato(c.get("factor", 1.0)),
                  _nu(c["P"] * c.get("factor", 1.0), "fuerza", sis)]
                 for i, c in enumerate(proyecto.cargas_puntuales, start=1)]
        out.append(tabla([("N°", "c"), (r"$x$ [m]", "r"), (rf"$P$ [{_e('fuerza', sis)}]", "r"), ("Factor", "r"),
                          (rf"$P$ aplicada [{_e('fuerza', sis)}]", "r")], filas, "Cargas puntuales"))
    if proyecto.cargas_distribuidas:
        filas = [[str(i), _y(c["x_ini"]), _y(c["x_fin"]), _nu(c["q"], "presion", sis), dato(c.get("factor", 1.0)),
                  _nu(c["q"] * c.get("factor", 1.0), "presion", sis)]
                 for i, c in enumerate(proyecto.cargas_distribuidas, start=1)]
        out.append(tabla([("N°", "c"), (r"$x_{\mathrm{ini}}$ [m]", "r"), (r"$x_{\mathrm{fin}}$ [m]", "r"),
                          (rf"$q$ [{_e('presion', sis)}]", "r"), ("Factor", "r"),
                          (rf"$q$ aplicada [{_e('presion', sis)}]", "r")], filas,
                         "Cargas distribuidas"))
    return "\n\n".join(x for x in out if x)


# --------------------------------------------------------------------------------------------- 3 sismo y norma
def _valor_campo(campo, valor) -> str:
    if campo.tipo == "lista":
        if campo.etiquetas and valor in campo.opciones:
            return tx(campo.etiquetas[campo.opciones.index(valor)])
        return tx(valor)
    return dato(float(valor))


def _datos_ingresados(proyecto: Proyecto, resultado: ResultadoCalculo) -> list[list]:
    from .calculo import datos_de_norma
    from .motor.normas import NORMAS
    try:
        datos = datos_de_norma(resultado.norma, proyecto.sismo["datos"])
    except ValueError:
        datos = {}
    filas = []
    for c in NORMAS[resultado.norma].campos():
        if c.clave == "z_vi" and datos.get("zona") != "VI":
            continue                                         # z_vi solo cuenta si la zona es VI
        if c.clave not in datos:
            continue
        filas.append([formula(c.etiqueta), _valor_campo(c, datos[c.clave]), tx(c.unidad) or "-"])
    return filas


def sec_sismo(proyecto: Proyecto, resultado: ResultadoCalculo) -> str:
    coef, minimos = resultado.coeficiente, resultado.minimos
    out = [r"\section{Sismo y criterios de la norma}", r"\subsection{Norma y condición}",
           rf"Norma: {tx(_norma_nombre(resultado.norma))}. Condición: {tx(texto_condicion(resultado.condicion))}."]
    filas = _datos_ingresados(proyecto, resultado)
    if filas:
        out.append(tabla([("Dato", "l"), ("Valor", "r"), ("Unidad", "l")], filas, "Datos ingresados para la norma"))
    out.append(r"\subsection{Coeficiente sísmico horizontal}")
    filas_p = [[tx(p.descripcion), formula(p.formula), _y(p.valor), tx(_cita_texto(p.cita))] for p in coef.pasos]
    out.append(tabla([("Descripción", "p{5.4cm}"), ("Fórmula", "l"), ("Valor", "r"), ("Referencia", "p{5.2cm}")],
                     filas_p, rf"Procedimiento para obtener $k_h$ ({tx(resultado.norma)})", tam=r"\footnotesize"))
    out.append(rf"Coeficiente sísmico horizontal de la condición pseudo-estática: $k_h = {kh_texto(coef.kh)}$.")
    kv = resultado.pseudoestatico.kv
    out.append(rf"Coeficiente sísmico vertical: $k_v = {num(kv, 3)}$"
               + (" (no se considera componente vertical)." if kv == 0 else " (dato del usuario, no proviene de la "
                                                                           "norma)."))
    out.append(r"\subsection{Factores de seguridad mínimos}")
    out.append(tabla([("Condición", "l"), ("FS mínimo", "r")],
                     [["Estática", num(minimos.estatico, 2)], ["Pseudo-estática", num(minimos.pseudoestatico, 2)]],
                     "Factores de seguridad mínimos"))
    out.append(r"\begin{itemize}[itemsep=1pt]" + "".join(rf"\item {tx(_cita_texto(c))}" + "\n" for c in minimos.citas)
               + r"\end{itemize}")
    return "\n\n".join(x for x in out if x)


# --------------------------------------------------------------------------------------------- 4 análisis
def sec_analisis(proyecto: Proyecto, resultado: ResultadoCalculo) -> str:
    from .calculo import grilla_efectiva
    a = proyecto.analisis
    out = [r"\section{Análisis}", r"\subsection{Modo y opciones}"]
    if resultado.modo == "busqueda":
        out.append("Se buscó el círculo crítico de cada método y de cada condición en una grilla de centros con "
                   "niveles de tangencia.")
    else:
        out.append("Se analizó un único círculo, definido por el usuario, en cada condición.")
    op = [["Métodos de cálculo", tx(nombres_calculados(resultado)), "-"],
          ["Número de dovelas", str(resultado.n_dovelas), "-"]]
    if "fellenius" in resultado.metodos:
        op.append(["Variante de Fellenius", "clásica" if resultado.variante == "clasica" else "Hvorslev", "-"])
    if resultado.modo == "busqueda":
        op += [["Profundidad mínima del círculo", dato(a["profundidad_min"]), "m"],
               ["Peso mínimo de la masa deslizante", _du(a["peso_min"], "fuerza", proyecto.unidades),
                _e("fuerza", proyecto.unidades)],
               ["Refinamiento alrededor del crítico", _si_no(a["refinar"]), "-"]]
    out.append(tabla([("Opción", "l"), ("Valor", "r"), ("Unidad", "l")], op, "Opciones del análisis"))
    if resultado.modo == "circulo":
        c = a["circulo"] or {}
        out.append(r"\subsection{Círculo definido}")
        out.append(tabla([("Dato", "l"), ("Valor", "r"), ("Unidad", "l")],
                         [[r"Centro $x_c$", _y(c.get("xc", 0.0)), "m"], [r"Centro $y_c$", _y(c.get("yc", 0.0)), "m"],
                          [r"Radio $R$", _y(c.get("R", 0.0)), "m"]], "Círculo definido por el usuario"))
        return "\n\n".join(out)
    try:
        g, t = grilla_efectiva(proyecto, resultado.modelo)
    except (ValueError, TypeError, KeyError):
        g = t = None
    if g is not None:
        propuesta = a["grilla"] is None or a["tangencias"] is None
        out.append(r"\subsection{Grilla de centros y tangencias}")
        if propuesta:
            out.append("Los datos no definidos por el usuario son los propuestos automáticamente por el programa a "
                       "partir de la geometría del terreno.")
        out.append(tabla([("Dato", "l"), ("Valor", "r"), ("Unidad", "l")], [
            [r"$x_c$ mínimo", _y(g.x_min), "m"], [r"$x_c$ máximo", _y(g.x_max), "m"],
            [r"$y_c$ mínimo", _y(g.y_min), "m"], [r"$y_c$ máximo", _y(g.y_max), "m"],
            ["Centros en $x$", str(g.nx), "-"], ["Centros en $y$", str(g.ny), "-"],
            ["Centros en total", str(g.nx * g.ny), "-"],
            [r"Tangencia más profunda $y_t$", _y(t.y_min), "m"], [r"Tangencia más alta $y_t$", _y(t.y_max), "m"],
            ["Niveles de tangencia", str(t.pasos), "-"]], "Grilla de centros y niveles de tangencia"))
    out.append(r"\subsection{Círculos evaluados}")
    filas, motivos = [], []
    doble = False
    for cond_clave, cond_nombre in CONDICIONES:
        b = resultado.condicion_de(cond_clave).busqueda
        if b is None:
            continue
        descartados = sum(b.descartados.values())
        filas.append([cond_nombre, str(b.evaluados), str(b.validos), str(descartados)])
        for motivo, n in sorted(b.descartados.items(), key=lambda kv: -kv[1]):
            motivos.append(f"{cond_nombre}: {tx(motivo)}: {n}")
            doble = doble or motivo.endswith("sin solución")
    out.append(tabla([("Condición", "l"), ("Evaluados", "r"), ("Válidos", "r"), ("Descartes", "r")], filas,
                     "Círculos de la búsqueda",
                     "Los evaluados incluyen los del refinamiento. Un círculo válido para un método puede ser "
                     "descartado para el otro por no tener solución, por lo que válidos y descartes pueden sumar "
                     "más que los evaluados." if doble else "Los evaluados incluyen los del refinamiento."))
    if motivos:
        out.append(r"Motivos de los descartes:" + "\n" + r"\begin{itemize}[itemsep=1pt]"
                   + "".join(rf"\item {m}" + "\n" for m in motivos) + r"\end{itemize}")
    return "\n\n".join(x for x in out if x)


# --------------------------------------------------------------------------------------------- 5 resultados
def estado_tex(v) -> str:
    """Estado de una verificación como marca de color: CUMPLE, NO CUMPLE, INESTABLE o sin resultado."""
    return {"cumple": r"\cumple{}", "no cumple": r"\nocumple{}", "inestable": r"\inestable{}",
            "sin resultado": r"\textcolor{gris}{sin resultado}"}[v.estado]


def _resultado_fs(crit, metodo: str):
    if crit is None:
        return None
    return crit.resultado(metodo)


def _tabla_critico(cond, sis: str = "tonf") -> str:
    """Círculo crítico, sumas y verificación de los métodos calculados de una condición."""
    cols = [("Concepto", "l")] + [(NOMBRE_METODO[m], "r") for m, _ in cond.nombres_metodos]
    celdas: dict[str, list[str]] = {k: [] for k in ("xc", "yc", "R", "xe", "xs", "n", "res", "act", "fs", "min",
                                                     "margen", "estado")}
    for met, _ in cond.nombres_metodos:
        crit = cond.critico(met)
        v = cond.verificacion(met)
        res = _resultado_fs(crit, met)
        valido = crit is not None and crit.discretizacion.valida
        d = crit.discretizacion if crit is not None else None
        c = crit.circulo if crit is not None else None
        celdas["xc"].append(_y(c.xc) if c else "-")
        celdas["yc"].append(_y(c.yc) if c else "-")
        celdas["R"].append(_y(c.R) if c else "-")
        celdas["xe"].append(_y(d.x_entrada) if valido else "-")
        celdas["xs"].append(_y(d.x_salida) if valido else "-")
        celdas["n"].append(str(len(d.dovelas)) if valido else "-")
        celdas["res"].append(_nu(res.suma_resistente, "fuerza", sis) if res is not None else "-")
        celdas["act"].append(_nu(res.suma_actuante, "fuerza", sis) if res is not None else "-")
        celdas["fs"].append(rf"\textbf{{{tx(fs_texto(v.fs))}}}")
        celdas["min"].append(num(v.minimo, 2))
        celdas["margen"].append(tx(margen_texto(v.margen)))
        celdas["estado"].append(estado_tex(v))
    etiquetas = [("xc", r"Centro $x_c$ [m]"), ("yc", r"Centro $y_c$ [m]"), ("R", r"Radio $R$ [m]"),
                 ("xe", r"Entrada en el terreno, $x$ [m]"), ("xs", r"Salida en el terreno, $x$ [m]"),
                 ("n", "Número de dovelas"), ("res", rf"$\Sigma$ resistente [{_e('fuerza', sis)}]"),
                 ("act", rf"$\Sigma$ actuante, con sismo [{_e('fuerza', sis)}]"), ("fs", "Factor de seguridad FS"),
                 ("min", "FS mínimo de la norma"), ("margen", r"Margen $FS/FS_{\min} - 1$"), ("estado", "Estado")]
    filas = [[et, *celdas[k]] for k, et in etiquetas]
    return tabla(cols, filas, "Círculo crítico y verificación")


def _sustitucion(cond, metodo: str, sis: str = "tonf") -> str:
    """FS = Σ resistente / Σ actuante con los valores del resultado (no recalcula: usa lo que ya hay)."""
    crit = cond.critico(metodo)
    res = _resultado_fs(crit, metodo)
    if res is None or res.fs is None:
        return ""
    act = sum(f.actuante for f in res.filas)
    sismo = sum(f.sismo for f in res.filas)
    fz = _e("fuerza", sis)
    if metodo == "janbu":
        simple = res.fs_sin_corregir if res.fs_sin_corregir is not None else res.fs
        lineas = [rf"$\Sigma$ actuante $= \Sigma N\sin\alpha + \Sigma k_h W = {_nu(act, 'fuerza', sis)} + "
                  rf"{_nu(sismo, 'fuerza', sis)} = {_nu(res.suma_actuante, 'fuerza', sis)}$ {fz}",
                  rf"$F = \dfrac{{\Sigma S\cos\alpha}}{{\Sigma\ \mathrm{{actuante}}}} = "
                  rf"\dfrac{{{_nu(res.suma_resistente, 'fuerza', sis)}}}{{{_nu(res.suma_actuante, 'fuerza', sis)}}} = "
                  rf"{tx(fs_texto(simple))}$"]
        if res.f0 is not None:
            lineas.append(rf"$FS = f_0\,F = {num(res.f0, 3)} \times {tx(fs_texto(simple))} = {tx(fs_texto(res.fs))}$")
        return r"\begin{calculo}" + r" \\ ".join(lineas) + r"\end{calculo}"
    lineas = [rf"$\Sigma$ actuante $= \Sigma W'\sin\alpha + \Sigma k_h W d/R = {_nu(act, 'fuerza', sis)} + "
              rf"{_nu(sismo, 'fuerza', sis)} = {_nu(res.suma_actuante, 'fuerza', sis)}$ {fz}",
              rf"$FS = \dfrac{{\Sigma\ \mathrm{{resistente}}}}{{\Sigma\ \mathrm{{actuante}}}} = "
              rf"\dfrac{{{_nu(res.suma_resistente, 'fuerza', sis)}}}{{{_nu(res.suma_actuante, 'fuerza', sis)}}} = "
              rf"{tx(fs_texto(res.fs))}$"]
    if metodo == "bishop":
        lineas.insert(0, rf"Bishop simplificado: {res.iteraciones} iteración(es) hasta la convergencia.")
    if res.lam is not None:
        lineas.insert(0, rf"{NOMBRE_METODO[metodo]}: $\lambda = {num(res.lam, 4)}$, con $F_m = F_f$ (equilibrio de "
                         r"momentos y de fuerzas).")
    return r"\begin{calculo}" + r" \\ ".join(lineas) + r"\end{calculo}"


def _cabecera_dovelas(sis: str = "tonf", metodo: str | None = None, con_m_alfa: bool = True) -> list[tuple[str, str]]:
    F, P = f"[{_e('fuerza', sis)}]", f"[{_e('presion', sis)}]"
    def h(a: str, u: str) -> str:
        return rf"\shortstack{{{a}\\{{}}{u}}}"
    cols = [("$n$", "c"), (h("$b$", "[m]"), "r"), (h(r"$\alpha$", r"[$^{\circ}$]"), "r"),
            (h(r"$\Delta l$", "[m]"), "r"), (h("$W$", F), "r"), (h("$Q$", F), "r"),
            (h("$c'$", P), "r"), (h(r"$\phi'$", r"[$^{\circ}$]"), "r"),
            (h("$u$", P), "r"), (h("Actuante", F), "r"), (h("Sismo", F), "r"),
            (h("Resistente", F), "r")]
    if con_m_alfa:
        cols.append((r"$m_\alpha$", "r"))
    if metodo in RIGUROSOS:
        cols.append((h("$N$", F), "r"))
    if metodo in ("spencer", "mp"):
        cols += [(h("$E$", F), "r"), (h("$X$", F), "r")]
    return cols


def _pie_dovelas(metodo: str, res) -> str:
    if metodo == "janbu":
        return (r"Actuante $= N\sin\alpha$ y sismo $= k_h W$; resistente $= S\cos\alpha$, con "
                r"$S = c'\,\Delta l + (N - u\,\Delta l)\tan\phi'$. Son fuerzas horizontales; el FS corregido "
                r"es $f_0\,F$.")
    if metodo in ("spencer", "mp"):
        return (rf"Actuante $= W'\sin\alpha$ y sismo $= k_h W d/R$; resistente $= S$ (momentos divididos por el radio), "
                rf"con $\lambda = {num(res.lam, 4)}$. $N$ es la fuerza normal en la base y $E$ y $X$, las fuerzas normal "
                r"y cortante entre dovelas en la cara del pie de cada dovela (compresión positiva).")
    if metodo == "bishop":
        return (r"Actuante $= W'\sin\alpha$ y sismo $= k_h W d/R$; resistente $= [c'\,b + (W' - u\,b)\tan\phi']/m_\alpha$. "
                r"Los términos son momentos divididos por el radio.")
    return (r"Actuante $= W'\sin\alpha$ y sismo $= k_h W d/R$; resistente $= c'\,\Delta l + (W'\cos\alpha - u\,\Delta l)"
            r"\tan\phi'$. Los términos son momentos divididos por el radio.")


def _tabla_dovelas(cond, cond_nombre: str, completo: bool, sis: str = "tonf", metodo: str = "bishop") -> str:
    crit = cond.critico(metodo)
    res = _resultado_fs(crit, metodo)
    corto = NOMBRES_CORTOS[metodo]
    if crit is None or res is None or not crit.discretizacion.valida or not res.filas:
        return f"El método de {corto} no dio solución para esta condición: no hay tabla de dovelas."
    dov = crit.discretizacion.dovelas
    con_m = any(f.m_alfa is not None for f in res.filas) and metodo != "fellenius"
    suma = lambda vals: num(sum(vals), 3)  # noqa: E731
    sumaf = lambda vals: _nu(sum(vals), "fuerza", sis)  # noqa: E731
    totales = [r"$\Sigma$", suma(d.b for d in dov), "", suma(d.largo_base for d in dov), sumaf(d.W for d in dov),
               sumaf(d.Q for d in dov), "", "", "", sumaf(f.actuante for f in res.filas),
               sumaf(f.sismo for f in res.filas), sumaf(f.resistente for f in res.filas)]
    if con_m:
        totales.append("")
    if metodo in RIGUROSOS:
        totales.append(sumaf(f.normal for f in res.filas) if metodo == "janbu" else "")
    if metodo in ("spencer", "mp"):
        totales += ["", ""]
    titulo = f"Dovelas del círculo crítico de {corto} - condición {cond_nombre.lower()}"
    pie = _pie_dovelas(metodo, res)
    if completo:
        filas = []
        for dv, f in zip(dov, res.filas):
            fila = [str(f.numero), num(dv.b, 3), num(dv.alfa, 2), num(dv.largo_base, 3),
                    _nu(dv.W, "fuerza", sis), _nu(dv.Q, "fuerza", sis), _nu(dv.c, "presion", sis),
                    num(dv.phi, 2), _nu(dv.u, "presion", sis), _nu(f.actuante, "fuerza", sis),
                    _nu(f.sismo, "fuerza", sis), _nu(f.resistente, "fuerza", sis)]
            if con_m:
                fila.append(num(f.m_alfa, 3) if f.m_alfa is not None else "-")
            if metodo in RIGUROSOS:
                fila.append(_nu(f.normal, "fuerza", sis) if f.normal is not None else "-")
            if metodo in ("spencer", "mp"):
                fila += [_nu(f.E, "fuerza", sis) if f.E is not None else "-",
                         _nu(f.X, "fuerza", sis) if f.X is not None else "-"]
            filas.append(fila)
        return tabla_larga(_cabecera_dovelas(sis, metodo, con_m), filas, titulo, totales, pie)
    cols = [(r"$\Sigma b$ [m]", "r"), (r"$\Sigma\,\Delta l$ [m]", "r"), (rf"$\Sigma W$ [{_e('fuerza', sis)}]", "r"),
            (rf"$\Sigma Q$ [{_e('fuerza', sis)}]", "r"), ("Actuante", "r"), ("Sismo", "r"), ("Resistente", "r")]
    fila = [totales[1], totales[3], totales[4], totales[5], totales[9], totales[10], totales[11]]
    return tabla(cols, [fila], f"Totales de las {len(dov)} dovelas del círculo crítico de {corto} - condición "
                               f"{cond_nombre.lower()}", pie)


def sec_resultados(proyecto: Proyecto, resultado: ResultadoCalculo, figs: dict | None = None,
                   opciones: OpcionesMemoria | None = None) -> str:
    figs = figs or {}
    opciones = opciones or OpcionesMemoria()
    out = [r"\section{Resultados}"]
    for cond_clave, cond_nombre in CONDICIONES:
        cond = resultado.condicion_de(cond_clave)
        sismo = ("sin sismo" if cond_clave == "estatico"
                 else rf"$k_h = {kh_texto(cond.kh)}$, $k_v = {num(cond.kv, 3)}$")
        out.append(rf"\subsection{{Condición {cond_nombre.lower()}}}")
        out.append(f"{'Círculo crítico de cada método' if resultado.modo == 'busqueda' else 'Círculo definido'}; "
                   f"{sismo}; FS mínimo de la norma: {num(cond.minimo, 2)}.")
        out.append(_tabla_critico(cond, proyecto.unidades))
        for met_clave, met_nombre in cond.nombres_metodos:
            crit = cond.critico(met_clave)
            out.append(rf"\paragraph{{{met_nombre}}}")
            if crit is None:
                out.append("Sin círculo crítico: ningún círculo válido dio solución con este método.")
                continue
            if not crit.discretizacion.valida:
                out.append(f"El círculo no es válido: {tx(crit.discretizacion.motivo)}.")
                continue
            if opciones.completo:
                out.append(_sustitucion(cond, met_clave, proyecto.unidades))
            out.append(figura(figs.get(f"critico_{cond_clave}_{met_clave}"),
                              f"Círculo crítico de {met_nombre} - condición {cond_nombre.lower()}.", r"\linewidth"))
            if resultado.modo == "busqueda" and opciones.incluir_mapa:
                out.append(figura(figs.get(f"mapa_{cond_clave}_{met_clave}"),
                                  f"Mapa de FS por centro de la grilla ({met_nombre}) - condición "
                                  f"{cond_nombre.lower()}.", r"\linewidth"))
        if opciones.incluir_dovelas:
            for met_clave, _ in cond.nombres_metodos:
                out.append(_tabla_dovelas(cond, cond_nombre, False, proyecto.unidades, met_clave))
    out.append(r"\subsection{Avisos del cálculo}")
    if resultado.avisos:
        out.append(lista_avisos(resultado.avisos))
    else:
        out.append("El cálculo no produjo avisos.")
    return "\n\n".join(x for x in out if x)


# --------------------------------------------------------------------------------------------- limitaciones
def _limite_equilibrio(resultado: ResultadoCalculo) -> str:
    """Qué equilibrio satisfacen (y cuál no) los métodos calculados."""
    parciales = [n for c, n in resultado.nombres_metodos if c in ("fellenius", "bishop", "janbu")]
    if "spencer" in resultado.metodos or "mp" in resultado.metodos:
        txt = "Spencer y Morgenstern-Price satisfacen el equilibrio de fuerzas y de momentos"
        if parciales:
            txt += f", pero {tx(_lista(parciales))} no resuelven el equilibrio completo de fuerzas entre dovelas"
        return txt + "; en todos se supone una función de las fuerzas entre dovelas o se las desprecia."
    return "no se resuelve el equilibrio completo de fuerzas entre dovelas."


def sec_limitaciones(proyecto: Proyecto, resultado: ResultadoCalculo) -> str:
    """Hechos del programa; sin frases legales."""
    if resultado.norma == "CE.020":
        sismo = ("el sismo se representa con el coeficiente horizontal $k_h$ que el profesional definió, porque la "
                 "norma CE.020 no da una fórmula para él")
    elif resultado.norma == "Personalizada":
        sismo = "el sismo se representa con el coeficiente horizontal $k_h$ que definió el usuario"
    else:
        sismo = (f"el sismo se representa con el coeficiente horizontal $k_h$ de la norma {tx(resultado.norma)} "
                 "(análisis pseudo-estático)")
    items = [
        "Solo se analizan superficies de falla circulares; no se evalúan superficies no circulares.",
        f"Se usan los métodos de {tx(nombres_calculados(resultado))}, por equilibrio límite en dos dimensiones y por "
        "metro de profundidad; " + _limite_equilibrio(resultado),
        "No se modelan grietas de tracción ni elementos de refuerzo (anclajes, geosintéticos, pilotes u otros).",
        f"En la condición pseudo-estática, {sismo}; no se hace un análisis dinámico.",
        "Las cargas externas se toman de servicio, sin mayorar, y no reciben fuerza sísmica.",
        "Si el nivel freático queda sobre el terreno, se recorta a la superficie y no se considera el agua embalsada.",
        "Los resultados dependen de la geometría, los estratos y los parámetros ingresados por el usuario; el "
        "programa no los verifica contra ensayos ni contra el sitio.",
        "La verificación de los datos, la interpretación de los resultados y su uso son responsabilidad del "
        "profesional que firma esta memoria.",
    ]
    return "\n\n".join([r"\section{Limitaciones y responsabilidad del profesional}",
                        r"\begin{itemize}[itemsep=2pt]" + "".join(rf"\item {i}" + "\n" for i in items)
                        + r"\end{itemize}"])


# --------------------------------------------------------------------------------------------- 6 resumen
def sec_resumen(proyecto: Proyecto, resultado: ResultadoCalculo) -> str:
    cumple, fallas = veredicto(resultado)
    out = [r"\section{Resumen y conclusiones}\label{sec:resumen}"]
    if cumple:
        out.append(r"\noindent\colorbox{negroestado}{\parbox{\dimexpr\linewidth-2\fboxsep}{\color{white}\textbf{\ding{51}\ El talud CUMPLE} los "
                   r"factores de seguridad mínimos de la norma en la condición estática y en la pseudo-estática, con "
                   + ("el método calculado" if len(resultado.metodos) == 1 else "todos los métodos calculados")
                   + ".}}")
    else:
        out.append(r"{\setlength{\fboxrule}{1.4pt}\noindent\fcolorbox{black}{white}{\parbox{\dimexpr\linewidth-2\fboxsep-2.8pt}{\textbf{\ding{55}\ El talud \textcolor{rojo}{NO "
                   r"CUMPLE}} los siguientes requisitos. El diseño debe corregirse antes de su presentación.}}}")
        out.append(r"\begin{enumerate}[itemsep=1pt]" + "".join(rf"\item {{\small {tx(f)}}}" + "\n" for f in fallas)
                   + r"\end{enumerate}")
    out.append(r"\subsection{Factores de seguridad}")
    filas = []
    for cond_clave, cond_nombre in CONDICIONES:
        cond = resultado.condicion_de(cond_clave)
        for met_clave, met_nombre in cond.nombres_metodos:
            v = cond.verificacion(met_clave)
            filas.append([cond_nombre, met_nombre, rf"\textbf{{{tx(fs_texto(v.fs))}}}", num(v.minimo, 2),
                          tx(margen_texto(v.margen)), estado_tex(v)])
    out.append(tabla([("Condición", "l"), ("Método", "l"), ("FS", "r"), ("FS mínimo", "r"), ("Margen", "r"),
                      ("Estado", "c")], filas, "Resumen de la verificación",
                     f"Norma {tx(resultado.norma)}, condición {tx(resultado.condicion)}. Cumple si FS $\\geq$ FS "
                     "mínimo; FS menor que 1.0 es inestable."))
    # una sola sección: las notas del proyecto y las observaciones de la memoria, sin repetir un mismo texto
    bloques: list[str] = []
    for texto in (proyecto.datos.get("notas", ""), proyecto.memoria.get("observaciones", "")):
        texto = texto.strip()
        if texto and not any(texto in b for b in bloques):
            bloques = [b for b in bloques if b not in texto] + [texto]
    if bloques:
        out.append(r"\subsection{Observaciones}")
        out.append("\n\n".join(parrafos(b) for b in bloques))
    return "\n\n".join(x for x in out if x)


# --------------------------------------------------------------------------------------------- anexos
# Referencias bibliográficas: solo las que aparecen en docs/bases_de_calculo.md
_REFERENCIAS = (
    "Fellenius (1927). Método ordinario de dovelas.",
    "Bishop (1955). Método simplificado de dovelas.",
    "Kramer (1996). Análisis pseudo-estático: fuerza sísmica horizontal en cada dovela.",
    "Janbu (1954, 1957). Método de dovelas con equilibrio de fuerzas y factor de corrección $f_0$.",
    "Spencer (1967). Método de dovelas con relación constante entre las fuerzas entre dovelas.",
    "Morgenstern y Price (1965). Método de dovelas con función de las fuerzas entre dovelas.",
    "Fredlund y Krahn (1977). Formulación general de equilibrio límite (GLE).",
    "Krahn (2003). The 2001 R.M. Hardy Lecture: The limits of limit equilibrium analyses. Can. Geotech. J. 40: 643-660.",
    "Agbelele et al. (2023), WJARR-2023-0874. Fellenius con presión de poros $u\\,\\Delta l$ y sobrecarga (variante "
    "clásica).",
    "Hvorslev y Turnbull. Variante de Fellenius con $u\\,\\Delta l\\cos^{2}\\alpha$.",
)


def _referencia_usada(ref: str, resultado: ResultadoCalculo) -> bool:
    """Solo se citan los métodos que se calcularon."""
    gle = _tiene(resultado, "spencer", "mp")
    reglas = {"Fellenius (1927)": _tiene(resultado, "fellenius"), "Hvorslev": _tiene(resultado, "fellenius"),
              "Agbelele": _tiene(resultado, "fellenius"), "Bishop (1955)": _tiene(resultado, "bishop"),
              "Janbu": _tiene(resultado, "janbu"), "Spencer (1967)": _tiene(resultado, "spencer"),
              "Morgenstern y Price": _tiene(resultado, "mp"), "Fredlund": gle, "Krahn": gle}
    for clave, usado in reglas.items():
        if ref.startswith(clave):
            return usado
    return True


def _citas_de_la_norma(resultado: ResultadoCalculo) -> list[str]:
    vistas: list[str] = []
    for c in [p.cita for p in resultado.coeficiente.pasos if p.cita is not None] + list(resultado.minimos.citas):
        t = _cita_texto(c)
        if t not in vistas:
            vistas.append(t)
    return vistas


def anexo_dovelas(proyecto: Proyecto, resultado: ResultadoCalculo) -> str:
    """Tablas de dovelas completas (nivel completo), en páginas horizontales para que se lean las 13 columnas."""
    out = [r"\begin{apaisado}", r"\section{Tablas de dovelas}",
           "Dovelas del círculo crítico de cada método y de cada condición, con los términos de la sumatoria del FS."]
    for cond_clave, cond_nombre in CONDICIONES:
        cond = resultado.condicion_de(cond_clave)
        for met_clave, _ in cond.nombres_metodos:
            out.append(_tabla_dovelas(cond, cond_nombre, True, proyecto.unidades, met_clave))
    out.append(r"\end{apaisado}")
    return "\n\n".join(out)


def anexo_adjuntos(logos: Logos) -> str:
    out = [r"\section{Documentos adjuntos}"]
    for i, (archivo, titulo) in enumerate(logos.adjuntos, start=1):
        pie = rf"\textbf{{Figura A{i}:}} {tx(titulo)}" if titulo.strip() else rf"\textbf{{Figura A{i}}}"
        lista = f"Figura A{i}: {tx(titulo)}" if titulo.strip() else f"Figura A{i}"
        out.append(r"\begin{figure}[H]\centering" + rf"\addcontentsline{{lof}}{{figure}}{{{lista}}}"
                   + rf"\includegraphics[width=\linewidth,height=0.8\textheight,"
                   rf"keepaspectratio]{{{archivo}}}" + "\n" + rf"\caption*{{{pie}}}\end{{figure}}")
    return "\n\n".join(out)


def anexos(proyecto: Proyecto, resultado: ResultadoCalculo, opciones: OpcionesMemoria | None = None,
           logos: Logos | None = None, papel: str = "A4") -> str:
    opciones = opciones or OpcionesMemoria()
    logos = logos or Logos()
    sis = proyecto.unidades
    F, P, G = _e("fuerza", sis), _e("presion", sis), _e("peso_unitario", sis)
    notacion = [
        (r"$FS$", "factor de seguridad (momento resistente / momento actuante)"),
        (r"$(x_c, y_c)$, $R$", "centro y radio del círculo de falla [m]"),
        (r"$b$, $\Delta l$", "ancho horizontal y longitud de la base de la dovela [m]"),
        (r"$\alpha$", r"inclinación de la base de la dovela [$^{\circ}$]"),
        (r"$W$, $Q$", f"peso de la dovela y carga externa sobre ella [{F}]"),
        (r"$W'$", rf"peso afectado por $k_v$ más la carga externa, $W(1 - k_v) + Q$ [{F}]"),
        (r"$c'$, $\phi'$", f"cohesión [{P}] y ángulo de fricción efectivos [$^{{\\circ}}$]"),
        (r"$u$", f"presión de poros en la base de la dovela [{P}]"),
        (r"$\gamma_{\mathrm{nat}}$, $\gamma_{\mathrm{sat}}$, $\gamma_w$", f"pesos unitarios natural, saturado y del agua [{G}]"),
        (r"$m_\alpha$", r"factor $\cos\alpha + \sin\alpha\tan\phi'/FS$"),
        (r"$k_h$, $k_v$", "coeficientes sísmicos horizontal y vertical"),
        (r"$d$", "brazo vertical entre el centro del círculo y el centroide de la dovela [m]"),
        (r"$y_t$", "nivel de tangencia: el círculo es tangente a la recta $y = y_t$ [m]"),
    ]
    if _tiene(resultado, *RIGUROSOS):
        notacion.insert(8, (r"$N$, $S$", f"fuerza normal total y resistencia al corte en la base de la dovela [{F}]"))
    if _tiene(resultado, "janbu"):
        notacion.append((r"$f_0$, $b_1$, $d/L$", "factor de corrección de Janbu, su coeficiente y la relación entre la "
                                                  "flecha máxima y la cuerda de la superficie de falla"))
    if _tiene(resultado, "spencer", "mp"):
        notacion += [(r"$E$, $X$", f"fuerzas normal y cortante entre dovelas [{F}]"),
                     (r"$\lambda$, $f(x)$", "porción de la función entre dovelas usada y la función ($X = \\lambda f E$)"),
                     (r"$F_m$, $F_f$", "factores de seguridad por equilibrio de momentos y de fuerzas")]
    refs = [r for r in _REFERENCIAS if _referencia_usada(r, resultado)] + [tx(t) for t in _citas_de_la_norma(resultado)]
    return "\n\n".join([
        r"\appendix", r"\section{Notación}",
        r"\begin{tabularx}{\linewidth}{@{}p{4.2cm}X@{}}" + " ".join(rf"{a} & {b} \\" for a, b in notacion)
        + r"\end{tabularx}",
        r"\section{Referencias}",
        r"\begin{enumerate}[itemsep=1pt]" + "".join(rf"\item {r}" + "\n" for r in refs) + r"\end{enumerate}",
        anexo_adjuntos(logos) if opciones.incluir_adjuntos and logos.adjuntos else "",
        anexo_dovelas(proyecto, resultado) if opciones.completo and opciones.incluir_dovelas else ""])


# --------------------------------------------------------------------------------------------- documento
def documento(proyecto: Proyecto, resultado: ResultadoCalculo, figs: dict | None = None,
              opciones: OpcionesMemoria | None = None, perfil: PerfilEmpresa | None = None,
              logos: Logos | None = None) -> str:
    """Texto LaTeX completo de la memoria. No recalcula: usa el resultado dado. `figs` son rutas a PNG.

    `perfil` (None = perfil vacío, sin leer el disco) y `logos` (nombres de las imágenes en la carpeta del documento)
    personalizan el documento; `generar` los arma desde el disco y el proyecto."""
    if resultado.cancelado:
        raise ValueError("El cálculo se canceló y sus resultados están incompletos: calcule de nuevo antes de generar "
                         "la memoria.")
    figs = figs or {}
    opciones = opciones or OpcionesMemoria()
    perfil = _perfil_o_defecto(perfil)
    logos = logos or Logos()
    papel = _papel(perfil, opciones.papel)
    titulo_doc = titulo_documento(proyecto)
    listas = [r"\listoffigures", r"\listoftables"] if opciones.incluir_listas else []
    partes = [preambulo(proyecto, titulo_doc, perfil, logos, papel), r"\begin{document}",
              portada(proyecto, resultado, titulo_doc, perfil, logos),
              r"\setcounter{page}{2}", r"\tableofcontents", *listas, r"\newpage",
              sec_general(proyecto, resultado, opciones), sec_datos(proyecto, resultado, figs),
              sec_sismo(proyecto, resultado), sec_analisis(proyecto, resultado),
              sec_resultados(proyecto, resultado, figs, opciones),
              sec_limitaciones(proyecto, resultado) if opciones.incluir_limitaciones else "",
              sec_resumen(proyecto, resultado), anexos(proyecto, resultado, opciones, logos, papel), r"\end{document}"]
    return re.sub(r"\n{3,}", "\n\n", "\n\n".join(x for x in partes if x))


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


def compilar_tex(ruta_tex: str) -> tuple[str, str]:
    """Compila un .tex con Tectonic en su carpeta. Devuelve (ruta del PDF, registro).

    FileNotFoundError (en español) si no hay Tectonic; RuntimeError con el final del registro si la compilación falla.
    """
    exe = buscar_tectonic()
    if exe is None:
        raise FileNotFoundError("No se encontró Tectonic (motor LaTeX). Instálelo o defina la variable TECTONIC con "
                                "la ruta de tectonic.exe. El archivo .tex quedó en:\n" + ruta_tex)
    carpeta, nombre = os.path.split(os.path.abspath(ruta_tex))
    proc = subprocess.run([exe, *opciones_tectonic(), "--keep-logs", nombre], cwd=carpeta, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=600, env=entorno_tectonic(),
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    log = (proc.stdout or "") + (proc.stderr or "")
    pdf = os.path.join(carpeta, os.path.splitext(nombre)[0] + ".pdf")
    if proc.returncode != 0 or not os.path.exists(pdf):
        raise RuntimeError("La compilación LaTeX falló. Revise el registro:\n" + log[-3000:])
    return pdf, log


def _extension(formato: str) -> str:
    return "jpg" if formato == "jpeg" else "png"


def _escribir_imagen(carpeta: str, nombre: str, entrada: dict) -> str:
    archivo = f"{nombre}.{_extension(entrada['formato'])}"
    with open(os.path.join(carpeta, archivo), "wb") as f:
        f.write(base64.b64decode(entrada["datos"]))
    return archivo


def escribir_imagenes(proyecto: Proyecto, carpeta: str, carpeta_perfil=None) -> Logos:
    """Copia a `carpeta` el logo de la empresa (del perfil), el del cliente y los adjuntos del proyecto."""
    logos = Logos()
    origen = _perfil.ruta_logo(carpeta_perfil)
    if origen is not None:
        logos.empresa = "logo_empresa.png"
        shutil.copy(origen, os.path.join(carpeta, logos.empresa))
    m = proyecto.memoria
    if m.get("logo_cliente"):
        logos.cliente = _escribir_imagen(carpeta, "logo_cliente", m["logo_cliente"])
    for i, a in enumerate(m.get("adjuntos", []), start=1):
        logos.adjuntos.append((_escribir_imagen(carpeta, f"adjunto_{i}", a), a.get("titulo", "")))
    return logos


def generar(proyecto: Proyecto, resultado: ResultadoCalculo, ruta_pdf: str, figs: dict | None = None,
            opciones: OpcionesMemoria | None = None, compilar: bool = True, perfil: PerfilEmpresa | None = None,
            carpeta_perfil=None) -> ResultadoMemoria:
    """Escribe el .tex, los logos, los adjuntos y las figuras en '<nombre>_archivos/' junto al PDF y lo compila.

    No recalcula: usa `resultado`. Con compilar=False solo escribe el .tex (útil para revisarlo o editarlo).
    `perfil=None` carga el perfil de empresa del disco; `carpeta_perfil` (None = la del usuario) también da el logo.
    Las pruebas y los scripts de ejemplo inyectan ambos para no tocar el perfil real.
    """
    ruta_pdf = os.path.abspath(ruta_pdf)
    base = os.path.splitext(ruta_pdf)[0]
    carpeta = base + "_archivos"
    os.makedirs(carpeta, exist_ok=True)
    if perfil is None:
        perfil = _perfil.cargar(carpeta_perfil)
    figs_locales = {}
    for clave, ruta in (figs or {}).items():
        if ruta and os.path.exists(ruta):
            destino = os.path.join(carpeta, os.path.basename(ruta))
            if os.path.abspath(ruta) != os.path.abspath(destino):
                shutil.copy(ruta, destino)
            figs_locales[clave] = destino
    logos = escribir_imagenes(proyecto, carpeta, carpeta_perfil)
    tex = documento(proyecto, resultado, figs_locales, opciones, perfil, logos)
    ruta_tex = os.path.join(carpeta, os.path.basename(base) + ".tex")
    with open(ruta_tex, "w", encoding="utf-8") as fh:
        fh.write(tex)
    cumple, fallas = veredicto(resultado)
    if not compilar:
        return ResultadoMemoria(None, ruta_tex, "", cumple, fallas)
    pdf_tmp, log = compilar_tex(ruta_tex)
    shutil.copy(pdf_tmp, ruta_pdf)
    return ResultadoMemoria(ruta_pdf, ruta_tex, log, cumple, fallas)
