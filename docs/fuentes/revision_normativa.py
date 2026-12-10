"""Contenido del PDF "Revisión normativa": valores y citas de cada norma tal como los usa el programa.

Todo sale del código (`taludes.motor.normas.NORMAS` y las tablas de cada módulo): si el programa cambia, el PDF
cambia con él. De `docs/bases_de_calculo.md` solo se leen las fechas de verificación y las direcciones de los textos
oficiales. Uso: `construir(doc)` con un `latex_doc.DocumentoLatex`; lo llama `generar_ayuda.py`.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ), str(Path(__file__).resolve().parent)]

from latex_doc import Crudo, DocumentoLatex  # noqa: E402
from taludes.memoria import sub  # noqa: E402
from taludes.motor.normas import NORMAS  # noqa: E402
from taludes.motor.normas import nec, nsr10  # noqa: E402

BASES = RAIZ / "docs" / "bases_de_calculo.md"

# Valores de entrada de los ejemplos. Los que tienen valor por defecto en el campo usan ese; los demás son valores
# ilustrativos del usuario: el kh y los FS mínimos de la validación ACADS 1(d) (tests/casos_geometria.py).
KH_ILUSTRATIVO = 0.15
FS_ILUSTRATIVOS = (1.3, 1.0)


# --------------------------------------------------------------------------------------------- utilidades
def s(texto) -> Crudo:
    """Texto con subíndices (`K_ST`, `a_max`) como LaTeX listo."""
    return Crudo(sub(texto))


def datos_ejemplo(codigo: str) -> dict:
    """Entradas del ejemplo: el valor por defecto de cada campo; si no lo hay, el valor ilustrativo."""
    d = {c.clave: c.defecto for c in NORMAS[codigo].campos() if c.defecto is not None}
    if codigo in ("CE.020", "Personalizada"):
        d["kh"] = KH_ILUSTRATIVO
    if codigo == "Personalizada":
        d["fs_estatico"], d["fs_pseudo"] = FS_ILUSTRATIVOS
    return d


def _num(v: float) -> str:
    return f"{v:.3f}".rstrip("0").rstrip(".") if abs(v) < 100 else f"{v:g}"


def cita_texto(c) -> str:
    return "-" if c is None else f"{c.norma}, {c.referencia}"


def fuentes(codigo: str) -> tuple[str, list[str]]:
    """(fecha de verificación, direcciones oficiales) de la norma, leídas de `docs/bases_de_calculo.md`."""
    texto = BASES.read_text(encoding="utf-8")
    patron = {"NEC": r"### Ecuador", "NSR-10": r"### Colombia", "CE.020": r"### Perú"}[codigo]
    trozos = re.split(r"(?m)^(?=#{2,3} )", texto)
    propios = [t for t in trozos if re.match(patron, t)]
    general = next(t for t in trozos if t.startswith("## 7b"))
    fecha = None
    for t in propios:
        m = re.search(r"\d{2}/\d{2}/\d{4}", t.splitlines()[0])
        fecha = fecha or (m.group(0) if m else None)
    if fecha is None:
        fecha = re.search(r"\d{2}/\d{2}/\d{4}", general.splitlines()[0]).group(0)
    urls = []
    for t in propios:
        for u in re.findall(r"https?://[^\s)]+", t):
            u = u.rstrip(".,;")
            if u not in urls:
                urls.append(u)
    return fecha, urls


def _rango(c) -> str:
    if c.tipo == "lista":
        return ", ".join(c.opciones)
    lo = "-" if c.minimo is None else _num(c.minimo)
    hi = "-" if c.maximo is None else _num(c.maximo)
    return f"{lo} a {hi}"


def tabla_campos(doc: DocumentoLatex, norma) -> None:
    filas = []
    for c in norma.campos():
        defecto = "-" if c.defecto is None else (c.defecto if isinstance(c.defecto, str) else _num(c.defecto))
        filas.append([s(c.etiqueta), {"numero": "número", "lista": "lista"}[c.tipo], c.unidad or "-", _rango(c), defecto, c.ayuda or "-"])
    doc.tabla(["Campo", "Tipo", "Unidad", "Valores o rango", "Por defecto", "Ayuda"], filas,
              ["l", "l", "l", "l", "l", "l"])
    for c in norma.campos():
        if c.etiquetas:
            doc.texto(f"Opciones de **{c.etiqueta}**:\n\n" + "\n".join(
                f"- `{o}`: {e}" for o, e in zip(c.opciones, c.etiquetas)), desplazar=0)


def tabla_pasos(doc: DocumentoLatex, coef, titulo: str) -> None:
    doc.cuerpo.append(rf"\paragraph{{{titulo}}}")
    filas = [[s(p.descripcion), s(p.formula), _num(p.valor), cita_texto(p.cita) if p.cita else "dato del usuario"]
             for p in coef.pasos]
    doc.tabla(["Paso", "Fórmula", "Valor", "Cita"], filas, ["l", "l", "c", "l"])


def tabla_fs(doc: DocumentoLatex, norma, datos: dict) -> None:
    filas = []
    for cond in ("permanente", "temporal"):
        fm = norma.fs_minimos(cond, datos)
        filas.append([cond.capitalize(), f"{fm.estatico:.2f}", f"{fm.pseudoestatico:.2f}",
                      "; ".join(cita_texto(c) for c in fm.citas)])
    doc.tabla(["Condición", "FS mínimo estático", "FS mínimo pseudo-estático", "Cita"], filas,
              ["l", "c", "c", "l"])


def _cita_de(coef, formula: str) -> str:
    return next((cita_texto(p.cita) for p in coef.pasos if p.formula == formula and p.cita), "-")


def _encabezado_norma(doc: DocumentoLatex, codigo: str, numero: bool = True) -> None:
    norma = NORMAS[codigo]
    doc.seccion(norma.nombre if codigo in norma.nombre else f"{codigo}: {norma.nombre}")
    doc.texto(f"**País:** {norma.pais}.", desplazar=0)
    if codigo != "Personalizada":
        fecha, urls = fuentes(codigo)
        doc.texto(f"**Verificada en el texto oficial el {fecha}** (según las bases de cálculo del programa).",
                  desplazar=0)
        doc.cuerpo.append(r"\par Textos oficiales:" + r"\begin{itemize}[itemsep=1pt,topsep=2pt]"
                          + "".join(rf"\item \url{{{u}}}" for u in urls) + r"\end{itemize}")


# --------------------------------------------------------------------------------------------- por norma
def _nec(doc: DocumentoLatex) -> None:
    n = NORMAS["NEC"]
    d = datos_ejemplo("NEC")
    perm = n.coeficiente_sismico(d, "permanente")
    temp = n.coeficiente_sismico(d, "temporal")
    _encabezado_norma(doc, "NEC")
    doc.subseccion("Datos que pide el programa")
    tabla_campos(doc, n)
    doc.subseccion("Tablas que usa")
    doc.texto(f"**Factor de zona Z** ({_cita_de(perm, 'Z')}). La zona VI admite Z mayor o igual que "
              f"{nec.Z_ZONA['VI']:g}; el programa pide el valor.", desplazar=0)
    doc.tabla(["Zona", *nec.ZONAS], [["Z", *[_num(nec.Z_ZONA[z]) for z in nec.ZONAS]]], ["l"] + ["c"] * 6)
    doc.texto(f"**Coeficiente de sitio Fa** ({_cita_de(perm, 'Fa')}). El perfil F requiere un estudio especial de "
              "respuesta de sitio y el programa no lo calcula.", desplazar=0)
    doc.tabla(["Perfil", *nec.ZONAS], [[p, *[_num(v) for v in nec.FA[p]]] for p in nec.PERFILES if p in nec.FA],
              ["l"] + ["c"] * 6)
    doc.subseccion("Coeficiente sísmico y factores de seguridad mínimos")
    doc.texto("kh se calcula como 0.6 veces la aceleración máxima a_max = Z·Fa. En condición temporal se toma el "
              f"{_num(temp.kh / perm.kh * 100)} % de kh.", desplazar=0)
    tabla_fs(doc, n, d)
    doc.subseccion("Ejemplo numérico")
    doc.texto("Entradas: " + ", ".join(f"{k} = {v}" for k, v in d.items()) + " (valores por defecto del programa).",
              desplazar=0)
    tabla_pasos(doc, perm, "Condición permanente")
    tabla_pasos(doc, temp, "Condición temporal")


def _nsr10(doc: DocumentoLatex) -> None:
    n = NORMAS["NSR-10"]
    d = datos_ejemplo("NSR-10")
    perm = n.coeficiente_sismico(d, "permanente")
    temp = n.coeficiente_sismico(d, "temporal")
    _encabezado_norma(doc, "NSR-10")
    doc.subseccion("Datos que pide el programa")
    tabla_campos(doc, n)
    doc.subseccion("Tablas que usa")
    doc.texto(f"**Coeficiente de sitio Fa** ({_cita_de(perm, 'Fa')}), con interpolación lineal para valores de "
              "Aa intermedios y el valor de la columna en los extremos.", desplazar=0)
    cab = [s("Perfil")] + [f"Aa = {_num(a)}" for a in nsr10._AA_NODOS]
    doc.tabla(cab, [[p, *[_num(v) for v in nsr10.FA[p]]] for p in nsr10.FA], ["l"] + ["c"] * 5)
    doc.texto(f"**Coeficiente de importancia I** ({_cita_de(perm, 'I')}).", desplazar=0)
    doc.tabla(["Grupo de uso", *nsr10.GRUPOS], [["I", *[f"{nsr10.IMPORTANCIA[g]:.2f}" for g in nsr10.GRUPOS]]],
              ["l"] + ["c"] * 4)
    doc.texto(f"**Relación K_ST/a_max mínima** ({_cita_de(perm, 'K_ST/a_max')}). El usuario puede ingresar una "
              "relación mayor.", desplazar=0)
    doc.tabla(["Clave", "Material", s("K_ST/a_max")],
              [[k, nsr10.ETIQUETAS_MATERIAL[k], f"{v:.2f}"] for k, v in nsr10.MATERIALES.items()], ["l", "l", "c"])
    doc.subseccion("Coeficiente sísmico y factores de seguridad mínimos")
    doc.texto("a_max = Aa·Fa·I (espectro de diseño en T = 0) y K_ST = (K_ST/a_max)·a_max. En condición temporal "
              f"(construcción) se toma el {_num(temp.kh / perm.kh * 100)} % de K_ST.", desplazar=0)
    tabla_fs(doc, n, d)
    doc.subseccion("Ejemplo numérico")
    doc.texto("Entradas: " + ", ".join(f"{k} = {v}" for k, v in d.items()) + " (valores por defecto del programa).",
              desplazar=0)
    tabla_pasos(doc, perm, "Condición permanente")
    tabla_pasos(doc, temp, "Condición temporal")


def _ce020(doc: DocumentoLatex) -> None:
    n = NORMAS["CE.020"]
    d = datos_ejemplo("CE.020")
    coef = n.coeficiente_sismico(d, "permanente")
    _encabezado_norma(doc, "CE.020")
    doc.subseccion("Datos que pide el programa")
    tabla_campos(doc, n)
    doc.subseccion("Coeficiente sísmico y factores de seguridad mínimos")
    doc.texto("La norma no da una fórmula para kh: solo indica que el coeficiente corresponde a un sismo de 475 años "
              "de periodo de retorno. El programa exige que el profesional lo ingrese y la memoria lo declara como "
              "criterio del ingeniero.", desplazar=0)
    tabla_fs(doc, n, d)
    doc.subseccion("Ejemplo numérico")
    doc.texto(f"Entrada: kh = {KH_ILUSTRATIVO:g}, valor ilustrativo del usuario (el mismo de la validación "
              "ACADS 1(d)).", desplazar=0)
    tabla_pasos(doc, coef, "Coeficiente sísmico")


def _personalizada(doc: DocumentoLatex) -> None:
    n = NORMAS["Personalizada"]
    d = datos_ejemplo("Personalizada")
    coef = n.coeficiente_sismico(d, "permanente")
    _encabezado_norma(doc, "Personalizada")
    doc.subseccion("Datos que pide el programa")
    tabla_campos(doc, n)
    doc.subseccion("Coeficiente sísmico y factores de seguridad mínimos")
    doc.texto("Todos los valores los define el usuario y no hay valores por defecto: si falta alguno, el programa "
              "no calcula. La memoria cita estos valores como definidos por el usuario.", desplazar=0)
    tabla_fs(doc, n, d)
    doc.subseccion("Ejemplo numérico")
    doc.texto(f"Entradas: kh = {KH_ILUSTRATIVO:g}, FS mínimo estático {FS_ILUSTRATIVOS[0]:g} y pseudo-estático "
              f"{FS_ILUSTRATIVOS[1]:g}, valores ilustrativos (los de la validación ACADS 1(d)).", desplazar=0)
    tabla_pasos(doc, coef, "Coeficiente sísmico")


def _decisiones(doc: DocumentoLatex) -> None:
    nec_t = NORMAS["NEC"].fs_minimos("temporal")
    doc.seccion("Decisiones de interpretación y pendientes")
    doc.texto(f"""
- **NEC, FS estático temporal.** La Tabla 4 de NEC-SE-GC da 1.25 y la Tabla 5 da {nec_t.estatico:.2f}. El programa usa
  {nec_t.estatico:.2f}, el valor más exigente, porque así cumple las dos tablas.
- **NSR-10, a_max.** H.5.2.5 pide la aceleración del espectro de diseño en periodo cero; en la figura A.2.6-1 ese valor
  es Aa·Fa·I. El programa usa a_max = Aa·Fa·I y K_ST = (K_ST/a_max)·a_max con la relación de la Tabla H.5.2-1.
- **NSR-10, condición temporal.** Se toma la columna "construcción" de la Tabla H.2.4-1 y el 50 % de los parámetros
  sísmicos, según su nota.
- **CE.020, kh.** La norma no da una fórmula. El valor lo ingresa el profesional y la memoria lo declara como criterio del
  ingeniero.
- **Perfil F.** El programa no calcula el perfil F (NEC y NSR-10): exige un estudio especial de respuesta de sitio.
- **Deformación sísmica.** La NEC pide además evaluar la deformación con Bray y Travasarou (2007); queda fuera del
  alcance del programa.
- **Pendiente.** La ayuda para obtener kh desde el factor Z de la norma peruana E.030 está aplazada hasta verificar esa
  norma. Mientras tanto, kh se ingresa a mano en CE.020.
""", desplazar=0)


# --------------------------------------------------------------------------------------------- documento
def construir(doc: DocumentoLatex) -> None:
    doc.seccion("Alcance y fuentes")
    doc.texto("""
Este documento resume los valores normativos que usa el programa y la cita de cada uno. Se genera a partir del propio
código del programa, así que no puede discrepar de él. Cada valor se verificó en el texto oficial de la norma; las
fechas y las direcciones aparecen en cada sección. Las citas indican la norma, el artículo o la tabla.

El programa verifica el factor de seguridad de cada método contra el mínimo de la norma elegida, en condición estática y
pseudo-estática (permanente y temporal). Un FS menor que 1.0 se rotula "inestable"; entre 1.0 y el mínimo, "no cumple".
""", desplazar=0)
    for f in (_nec, _nsr10, _ce020, _personalizada):
        doc.salto()
        f(doc)
    doc.salto()
    _decisiones(doc)
