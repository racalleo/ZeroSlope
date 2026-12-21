"""Proyecto del programa: datos del talud en forma editable (listas de listas), JSON y enlace con el motor.

Sin Qt. Unidades MKS: m, tonf (por metro de profundidad), tonf/m³, tonf/m², grados.
"""

from __future__ import annotations

import base64
import binascii
import copy
import functools
import io
import json
import math
from dataclasses import asdict, dataclass, field

from . import unidades as _unidades
from .motor.analisis import validar_metodos as _validar_metodos_motor
from .motor.busqueda import GrillaCentros, Tangencias
from .motor.geometria import Polilinea, cruces
from .motor.metodos import VARIANTES_FELLENIUS
from .motor.modelo import CargaDistribuida, CargaPuntual, Circulo, Material, Modelo
from .motor.normas import NORMAS

FORMATO = 1
SEP_X = 0.01                      # separación mínima en x entre vértices vecinos (m)
CLAVES_DATOS = ("proyecto", "ubicacion", "cliente", "calculista", "fecha", "notas",
                # datos del documento de la memoria (se editan en la ventana Memoria)
                "codigo", "titulo_calculista", "registro", "revisor", "numero_memoria", "revision", "plano")
NORMAS_POR_PAIS = {"Ecuador": ["NEC", "Personalizada"],
                   "Colombia": ["NSR-10", "Personalizada"],
                   "Perú": ["CE.020", "Personalizada"],
                   "Otro": ["Personalizada"]}
MODOS_ANALISIS = ("busqueda", "circulo")
KV_MAX = 0.5
N_DOVELAS_MIN, N_DOVELAS_MAX = 5, 200
TRAMAS = ("ninguna", "arena", "arcilla", "limo", "grava", "relleno", "roca", "turba")    # solo dibujo


MAX_REVISIONES = 12
MAX_ANCHO_IMAGEN = 1600
MAX_BYTES_IMAGENES = 8 * 1024 * 1024         # logo del cliente + adjuntos (bytes ya reducidos)
CAMPOS_REVISION = ("rev", "fecha", "elaboro", "descripcion")
TEXTOS_MEMORIA = ("alcance", "observaciones")


def _memoria_defecto() -> dict:
    return {"alcance": None, "observaciones": "", "revisiones": [], "logo_cliente": None, "adjuntos": []}


def _preparar_imagen(datos: bytes) -> dict:
    """Valida la imagen con Pillow, la reduce a 1600 px de ancho como máximo y la devuelve como
    {"formato": "png"|"jpeg", "datos": base64}. ValueError en español si no es una imagen."""
    from PIL import Image, UnidentifiedImageError
    if not isinstance(datos, (bytes, bytearray)) or not datos:
        raise ValueError("la imagen está vacía")
    try:
        with Image.open(io.BytesIO(bytes(datos))) as img:
            img.load()
            es_jpeg = img.format == "JPEG"
            im = img.copy()
    except (UnidentifiedImageError, OSError):
        raise ValueError("el archivo no es una imagen válida (use PNG o JPG)") from None
    if im.width > MAX_ANCHO_IMAGEN:
        im = im.resize((MAX_ANCHO_IMAGEN, max(1, round(im.height * MAX_ANCHO_IMAGEN / im.width))), Image.LANCZOS)
    salida = io.BytesIO()
    if es_jpeg:
        im.convert("RGB").save(salida, format="JPEG", quality=85)
        formato = "jpeg"
    else:
        im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB").save(salida, format="PNG", optimize=True)
        formato = "png"
    return {"formato": formato, "datos": base64.b64encode(salida.getvalue()).decode("ascii")}


def _bytes_imagen(entrada: dict | None) -> int:
    if not entrada:
        return 0
    try:
        return len(base64.b64decode(entrada["datos"], validate=True))
    except (KeyError, TypeError, ValueError, binascii.Error):
        return 0


def _validar_imagen_guardada(e, nombre: str, con_titulo: bool = False) -> dict:
    claves = {"formato", "datos"} | ({"titulo"} if con_titulo else set())
    if not isinstance(e, dict) or set(e) != claves:
        raise ValueError(f"{nombre} no tiene el formato esperado")
    if e["formato"] not in ("png", "jpeg") or not isinstance(e["datos"], str):
        raise ValueError(f"{nombre} no tiene el formato esperado")
    if con_titulo and not isinstance(e["titulo"], str):
        raise ValueError(f"{nombre} no tiene el formato esperado")
    try:
        base64.b64decode(e["datos"], validate=True)
    except (ValueError, binascii.Error):
        raise ValueError(f"{nombre} está dañada") from None
    return dict(e)


def _validar_revisiones(lista) -> list:
    if not isinstance(lista, (list, tuple)):
        raise ValueError("las revisiones deben ser una lista")
    if len(lista) > MAX_REVISIONES:
        raise ValueError(f"la tabla de revisiones admite como máximo {MAX_REVISIONES} filas")
    out = []
    for i, f in enumerate(lista, start=1):
        if not isinstance(f, dict) or set(f) - set(CAMPOS_REVISION):
            raise ValueError(f"la revisión {i} debe tener solo los campos {', '.join(CAMPOS_REVISION)}")
        fila = {}
        for k in CAMPOS_REVISION:
            v = f.get(k, "")
            if not isinstance(v, str):
                raise ValueError(f"el campo {k} de la revisión {i} debe ser texto")
            fila[k] = v
        out.append(fila)
    return out


def _validar_memoria(m) -> dict:
    """Valida y normaliza el diccionario `memoria` completo (archivos antiguos sin él reciben los valores por omisión)."""
    if not isinstance(m, dict):
        raise ValueError("la memoria debe ser un diccionario")
    sobran = set(m) - set(_memoria_defecto())
    if sobran:
        raise ValueError(f"campo(s) de memoria desconocido(s): {', '.join(sorted(sobran))}")
    r = {**_memoria_defecto(), **copy.deepcopy(m)}
    if r["alcance"] is not None and not isinstance(r["alcance"], str):
        raise ValueError("el alcance debe ser texto o None")
    if not isinstance(r["observaciones"], str):
        raise ValueError("las observaciones deben ser texto")
    r["revisiones"] = _validar_revisiones(r["revisiones"])
    if r["logo_cliente"] is not None:
        r["logo_cliente"] = _validar_imagen_guardada(r["logo_cliente"], "el logo del cliente")
    if not isinstance(r["adjuntos"], list):
        raise ValueError("los adjuntos deben ser una lista")
    r["adjuntos"] = [_validar_imagen_guardada(a, f"el adjunto {i}", True) for i, a in enumerate(r["adjuntos"], start=1)]
    _revisar_total_imagenes(r)
    return r


def _revisar_total_imagenes(m: dict) -> None:
    total = _bytes_imagen(m["logo_cliente"]) + sum(_bytes_imagen(a) for a in m["adjuntos"])
    if total > MAX_BYTES_IMAGENES:
        raise ValueError("el logo del cliente y los adjuntos pesan más de 8 MB en total; quite o reduzca imágenes")


@dataclass
class MaterialDatos:
    """Material de la biblioteca (editable). `color` es hex y solo sirve para el dibujo."""

    nombre: str
    gamma_nat: float
    gamma_sat: float
    c: float
    phi: float
    color: str = "#cccccc"
    trama: str = "ninguna"

    def __post_init__(self):
        if self.trama not in TRAMAS:
            raise ValueError(f"la trama debe ser una de {', '.join(TRAMAS)} (se recibió {self.trama!r})")


def _atomica(fn):
    """La operación o se hace completa o el proyecto queda como estaba (si lanza, se restaura el estado)."""
    @functools.wraps(fn)
    def envoltura(self, *args, **kw):
        estado = copy.deepcopy(self.__dict__)
        try:
            return fn(self, *args, **kw)
        except Exception:
            self.__dict__.clear()
            self.__dict__.update(estado)
            raise
    return envoltura


def _finito(*valores, nombre: str = "el valor") -> None:
    for v in valores:
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v):
            raise ValueError(f"{nombre} debe ser un número finito (se recibió {v!r})")


def _datos_vacios() -> dict:
    return {k: "" for k in CLAVES_DATOS}


def _sismo_defecto() -> dict:
    return {"datos": {}, "kv": 0.0}


def _analisis_defecto() -> dict:
    return {"modo": "busqueda", "circulo": None, "grilla": None, "tangencias": None, "n_dovelas": 30,
            "variante": "clasica", "profundidad_min": 0.5, "peso_min": 0.0, "refinar": True,
            "metodos": ["bishop", "mp"]}


METODOS_ARCHIVO_ANTIGUO = ["bishop", "fellenius"]   # un .talud sin la clave "metodos" se calculaba con estos dos


_CAMPOS_GRILLA = ("x_min", "x_max", "y_min", "y_max", "nx", "ny")
_CAMPOS_TANGENCIAS = ("y_min", "y_max", "pasos")


def _dict_exacto(valor, claves: tuple, nombre: str) -> dict:
    if not isinstance(valor, dict) or set(valor) != set(claves):
        raise ValueError(f"{nombre} debe tener exactamente los campos {', '.join(claves)}")
    return dict(valor)


def _entero(valor, nombre: str) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise ValueError(f"{nombre} debe ser un número entero (se recibió {valor!r})")
    return valor


def _validar_metodos(metodos) -> tuple[str, ...]:
    """Métodos elegidos, sin repetir y en el orden del registro (ValueError en español si hay uno desconocido o
    ninguno)."""
    return _validar_metodos_motor(metodos)


def _validar_analisis(a: dict) -> dict:
    """Valida y normaliza el diccionario `analisis` completo; ValueError en español si algo no es válido."""
    if not isinstance(a, dict):
        raise ValueError("el análisis debe ser un diccionario")
    sobran = set(a) - set(_analisis_defecto())
    if sobran:
        raise ValueError(f"campo(s) de análisis desconocido(s): {', '.join(sorted(sobran))}")
    r = {**_analisis_defecto(), **a}
    if r["modo"] not in MODOS_ANALISIS:
        raise ValueError(f"el modo de análisis debe ser 'busqueda' o 'circulo' (se recibió {r['modo']!r})")
    if r["circulo"] is not None:
        c = _dict_exacto(r["circulo"], ("xc", "yc", "R"), "el círculo")
        _finito(*c.values(), nombre="los datos del círculo")
        Circulo(**{k: float(v) for k, v in c.items()})
        r["circulo"] = {k: float(v) for k, v in c.items()}
    if r["grilla"] is not None:
        g = _dict_exacto(r["grilla"], _CAMPOS_GRILLA, "la grilla")
        _finito(*(g[k] for k in ("x_min", "x_max", "y_min", "y_max")), nombre="la grilla")
        for k in ("nx", "ny"):
            _entero(g[k], k)
        GrillaCentros(**g)
        r["grilla"] = {k: (g[k] if k in ("nx", "ny") else float(g[k])) for k in _CAMPOS_GRILLA}
    if r["tangencias"] is not None:
        t = _dict_exacto(r["tangencias"], _CAMPOS_TANGENCIAS, "las tangencias")
        _finito(t["y_min"], t["y_max"], nombre="las tangencias")
        _entero(t["pasos"], "pasos")
        Tangencias(**t)
        r["tangencias"] = {k: (t[k] if k == "pasos" else float(t[k])) for k in _CAMPOS_TANGENCIAS}
    n = _entero(r["n_dovelas"], "el número de dovelas")
    if not N_DOVELAS_MIN <= n <= N_DOVELAS_MAX:
        raise ValueError(f"el número de dovelas debe estar entre {N_DOVELAS_MIN} y {N_DOVELAS_MAX} (se recibió {n})")
    if r["variante"] not in VARIANTES_FELLENIUS:
        raise ValueError(f"la variante de Fellenius debe ser 'clasica' o 'hvorslev' (se recibió {r['variante']!r})")
    for k, nombre in (("profundidad_min", "la profundidad mínima"), ("peso_min", "el peso mínimo")):
        _finito(r[k], nombre=nombre)
        if r[k] < 0:
            raise ValueError(f"{nombre} no puede ser negativo (se recibió {r[k]})")
        r[k] = float(r[k])
    if not isinstance(r["refinar"], bool):
        raise ValueError("refinar debe ser verdadero o falso")
    if not isinstance(r["metodos"], (list, tuple)) or not all(isinstance(m, str) for m in r["metodos"]):
        raise ValueError("los métodos deben ser una lista de claves")
    r["metodos"] = list(_validar_metodos(r["metodos"]))
    return r


def _analisis_de_archivo(a) -> dict:
    """Copia el análisis de un archivo. Si no trae `metodos` (archivo anterior a Janbu, Spencer y M-P) se calcula con
    Fellenius y Bishop, como antes, para que su resultado no cambie."""
    a = copy.deepcopy(a)
    if isinstance(a, dict) and "metodos" not in a:
        a["metodos"] = list(METODOS_ARCHIVO_ANTIGUO)
    return a


def _validar_unidades(u) -> str:
    if u not in _unidades.SISTEMAS:
        raise ValueError(f"el sistema de unidades debe ser uno de {', '.join(_unidades.SISTEMAS)} (se recibió {u!r})")
    return u


def _validar_sismo(s: dict) -> dict:
    if not isinstance(s, dict) or set(s) - {"datos", "kv"}:
        raise ValueError("el sismo debe tener solo los campos datos y kv")
    r = {**_sismo_defecto(), **s}
    if not isinstance(r["datos"], dict):
        raise ValueError("los datos de la norma deben ser un diccionario")
    _finito(r["kv"], nombre="kv")
    if not 0.0 <= r["kv"] <= KV_MAX:
        raise ValueError(f"kv debe estar entre 0 y {KV_MAX:g} (se recibió {r['kv']:g})")
    r["kv"] = float(r["kv"])
    r["datos"] = dict(r["datos"])
    return r


@dataclass
class Proyecto:
    datos: dict = field(default_factory=_datos_vacios)
    pais: str = "Ecuador"
    norma: str = "NEC"
    condicion: str = "permanente"
    superficie: list = field(default_factory=lambda: [[0.0, 5.0], [30.0, 5.0]])
    contactos: list = field(default_factory=list)
    nivel_freatico: list | None = None
    y_fondo: float = 0.0
    materiales: list = field(default_factory=list)
    asignacion: list = field(default_factory=lambda: [0])
    cargas_puntuales: list = field(default_factory=list)
    cargas_distribuidas: list = field(default_factory=list)
    gamma_w: float = 1.0
    sismo: dict = field(default_factory=_sismo_defecto)
    analisis: dict = field(default_factory=_analisis_defecto)
    unidades: str = "tonf"       # sistema de presentación ("tonf", "kN" o "kgf"); los valores guardados son siempre tonf, m
    memoria: dict = field(default_factory=_memoria_defecto)   # textos, revisiones, logo del cliente y adjuntos de la memoria

    # ------------------------------------------------------------------ serialización
    def a_dict(self) -> dict:
        d = asdict(self)
        d["formato"] = FORMATO
        return d

    @classmethod
    def desde_dict(cls, d: dict) -> "Proyecto":
        if not isinstance(d, dict) or d.get("formato") != FORMATO:
            raise ValueError(f"formato de archivo desconocido ({d.get('formato') if isinstance(d, dict) else d!r}); "
                             f"este programa lee el formato {FORMATO}")
        base = cls()
        datos = _datos_vacios()
        datos.update({k: str(v) for k, v in d.get("datos", {}).items()})
        mats = [MaterialDatos(**m) for m in d.get("materiales", [])]
        return cls(
            datos=datos,
            pais=d.get("pais", base.pais), norma=d.get("norma", base.norma),
            condicion=d.get("condicion", base.condicion),
            superficie=copy.deepcopy(d.get("superficie", base.superficie)),
            contactos=copy.deepcopy(d.get("contactos", [])),
            nivel_freatico=copy.deepcopy(d.get("nivel_freatico")),
            y_fondo=d.get("y_fondo", base.y_fondo),
            materiales=mats,
            asignacion=list(d.get("asignacion", base.asignacion)),
            cargas_puntuales=copy.deepcopy(d.get("cargas_puntuales", [])),
            cargas_distribuidas=copy.deepcopy(d.get("cargas_distribuidas", [])),
            gamma_w=d.get("gamma_w", base.gamma_w),
            sismo=_validar_sismo(copy.deepcopy(d.get("sismo", {}))),
            analisis=_validar_analisis(_analisis_de_archivo(d.get("analisis", {}))),
            unidades=_validar_unidades(d.get("unidades", base.unidades)),
            memoria=_validar_memoria(d.get("memoria", {})))

    def guardar(self, ruta: str) -> None:
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(self.a_dict(), f, indent=2, ensure_ascii=False)

    @classmethod
    def abrir(cls, ruta: str) -> "Proyecto":
        with open(ruta, encoding="utf-8") as f:
            try:
                d = json.load(f)
            except json.JSONDecodeError as e:
                raise ValueError(f"el archivo no es un proyecto válido: {e}") from e
        return cls.desde_dict(d)

    def copia(self) -> "Proyecto":
        return copy.deepcopy(self)

    @classmethod
    def desde_modelo(cls, modelo: Modelo, **campos) -> "Proyecto":
        """Proyecto equivalente a un `Modelo` del motor (un material por estrato; las unidades no se convierten).
        `campos` completa o reemplaza campos del proyecto (norma, datos, etc.)."""
        mats = [MaterialDatos(m.nombre, m.gamma_nat, m.gamma_sat, m.c, m.phi) for m in modelo.materiales]
        return cls(
            superficie=[list(p) for p in modelo.superficie.puntos],
            contactos=[[list(p) for p in c.puntos] for c in modelo.contactos],
            nivel_freatico=([list(p) for p in modelo.nivel_freatico.puntos] if modelo.nivel_freatico is not None
                            else None),
            y_fondo=modelo.y_fondo, materiales=mats, asignacion=list(range(len(mats))), gamma_w=modelo.gamma_w,
            **campos)

    # ------------------------------------------------------------------ enlace con el motor
    def _revisar_asignacion(self) -> None:
        if len(self.asignacion) != len(self.contactos) + 1:
            raise ValueError(f"hay {len(self.contactos) + 1} estratos y {len(self.asignacion)} materiales asignados")
        for e, i in enumerate(self.asignacion, start=1):
            if not (isinstance(i, int) and 0 <= i < len(self.materiales)):
                raise ValueError(f"el estrato {e} usa un material que no existe (índice {i})")

    def a_modelo(self) -> Modelo:
        """Construye el `Modelo` del motor. Deja pasar los ValueError del motor (en español)."""
        self._revisar_asignacion()
        return Modelo(
            superficie=Polilinea(tuple(map(tuple, self.superficie))),
            materiales=tuple(Material(m.nombre, m.gamma_nat, m.gamma_sat, m.c, m.phi)
                             for m in (self.materiales[i] for i in self.asignacion)),
            y_fondo=self.y_fondo,
            contactos=tuple(Polilinea(tuple(map(tuple, c))) for c in self.contactos),
            nivel_freatico=(Polilinea(tuple(map(tuple, self.nivel_freatico)))
                            if self.nivel_freatico is not None else None),
            cargas_puntuales=tuple(CargaPuntual(c["x"], c["P"], c.get("factor", 1.0))
                                   for c in self.cargas_puntuales),
            cargas_distribuidas=tuple(CargaDistribuida(c["x_ini"], c["x_fin"], c["q"], c.get("factor", 1.0))
                                      for c in self.cargas_distribuidas),
            gamma_w=self.gamma_w)

    def problemas(self) -> list[str]:
        """Mensajes de validación (lista vacía = válido). No lanza."""
        try:
            self.a_modelo()
        except (ValueError, TypeError, KeyError) as e:
            return [str(e)]
        return []

    # ------------------------------------------------------------------ edición de líneas
    def linea(self, ref: tuple) -> list:
        """Lista viva de puntos de `ref`: ("superficie",), ("contacto", k) o ("freatico",)."""
        tipo = ref[0]
        if tipo == "superficie":
            return self.superficie
        if tipo == "contacto":
            k = ref[1]
            if not 0 <= k < len(self.contactos):
                raise ValueError(f"el contacto {k + 1} no existe")
            return self.contactos[k]
        if tipo == "freatico":
            if self.nivel_freatico is None:
                raise ValueError("no hay nivel freático")
            return self.nivel_freatico
        raise ValueError(f"línea desconocida: {ref!r}")

    def _dependientes(self) -> list:
        """Líneas cuyos extremos siguen el ancho de la superficie."""
        return self.contactos + ([self.nivel_freatico] if self.nivel_freatico is not None else [])

    def _ajustar_ancho(self, puntos) -> list:
        """Valida los puntos, estira los extremos al ancho de la superficie y descarta los interiores fuera."""
        pts = [[float(x), float(y)] for x, y in puntos]
        _finito(*(v for p in pts for v in p), nombre="las coordenadas")
        Polilinea(tuple(map(tuple, pts)))          # valida: al menos 2 puntos y x creciente
        x0, x1 = self.superficie[0][0], self.superficie[-1][0]
        interior = [p for p in pts[1:-1] if x0 + SEP_X < p[0] < x1 - SEP_X]
        return [[x0, pts[0][1]], *interior, [x1, pts[-1][1]]]

    def _minimo_y(self) -> float:
        """Punto más bajo del terreno y de los contactos recortados (el criterio del motor para y_fondo)."""
        minimo = min(y for _, y in self.superficie)
        try:
            sup = Polilinea(tuple(map(tuple, self.superficie)))
            lineas = [Polilinea(tuple(map(tuple, c))) for c in self.contactos]
            xs = set(sup.vertices_x())
            for c in lineas:
                xs.update(c.vertices_x())
                xs.update(cruces(c, sup, sup.x_min, sup.x_max))
            for c in lineas:
                for x in xs:
                    if sup.x_min <= x <= sup.x_max and c.x_min <= x <= c.x_max:
                        minimo = min(minimo, c.y_en(x), sup.y_en(x))
        except ValueError:
            pass
        return minimo

    @_atomica
    def mover_punto(self, ref: tuple, i: int, x: float, y: float) -> None:
        L = self.linea(ref)
        n = len(L)
        if not 0 <= i < n:
            raise ValueError(f"el punto {i + 1} no existe")
        _finito(x, y, nombre="las coordenadas")
        extremo = i in (0, n - 1)
        if ref[0] != "superficie" and extremo:
            L[i][1] = float(y)                     # el x de los extremos lo fija la superficie
            return
        lo = L[i - 1][0] + SEP_X if i > 0 else -math.inf
        hi = L[i + 1][0] - SEP_X if i < n - 1 else math.inf
        if lo > hi:
            raise ValueError("no hay espacio entre los puntos vecinos para mover este punto")
        x = min(max(float(x), lo), hi)
        if ref[0] == "superficie" and extremo:
            for lin in self._dependientes():
                j = 0 if i == 0 else len(lin) - 1
                vecino = lin[1][0] if i == 0 else lin[-2][0]
                if (vecino - x if i == 0 else x - vecino) < SEP_X:
                    raise ValueError("el extremo chocaría con un vértice de un contacto o del nivel freático; "
                                     "mueva primero ese vértice")
                lin[j][0] = x
        L[i] = [x, float(y)]

    @_atomica
    def insertar_punto(self, ref: tuple, i: int, x: float, y: float) -> None:
        L = self.linea(ref)
        if not 1 <= i <= len(L) - 1:
            raise ValueError("no se puede insertar fuera de los extremos: el ancho lo fija la superficie")
        _finito(x, y, nombre="las coordenadas")
        if not L[i - 1][0] < x < L[i][0]:
            raise ValueError(f"x = {x} debe quedar entre los vecinos ({L[i - 1][0]} y {L[i][0]})")
        L.insert(i, [float(x), float(y)])

    @_atomica
    def borrar_punto(self, ref: tuple, i: int) -> None:
        L = self.linea(ref)
        if len(L) <= 2:
            raise ValueError("una línea necesita al menos 2 puntos")
        if not 0 <= i < len(L):
            raise ValueError(f"el punto {i + 1} no existe")
        if i in (0, len(L) - 1):
            raise ValueError("los extremos no se pueden borrar (fijan el ancho del modelo); muévalos")
        del L[i]

    @_atomica
    def poner_superficie(self, puntos) -> None:
        pts = [[float(x), float(y)] for x, y in puntos]
        _finito(*(v for p in pts for v in p), nombre="las coordenadas")
        Polilinea(tuple(map(tuple, pts)))
        self.superficie = pts
        self.contactos = [self._ajustar_ancho(c) for c in self.contactos]
        if self.nivel_freatico is not None:
            self.nivel_freatico = self._ajustar_ancho(self.nivel_freatico)
        minimo = self._minimo_y()
        if self.y_fondo >= minimo:
            self.y_fondo = minimo - 2.0

    def _altura_media(self, linea, xs) -> float:
        sup = Polilinea(tuple(map(tuple, self.superficie)))
        lin = Polilinea(tuple(map(tuple, linea)))
        return sum(min(lin.y_en(x), sup.y_en(x)) for x in xs) / len(xs)

    @_atomica
    def agregar_contacto(self, puntos) -> int:
        nuevo = self._ajustar_ancho(puntos)
        xs = [p[0] for p in nuevo]
        media = self._altura_media(nuevo, xs)
        k = sum(1 for c in self.contactos if self._altura_media(c, xs) >= media)
        self.contactos.insert(k, nuevo)
        self.asignacion.insert(k, self.asignacion[k])
        return k

    @_atomica
    def borrar_contacto(self, k: int) -> None:
        if not 0 <= k < len(self.contactos):
            raise ValueError(f"el contacto {k + 1} no existe")
        del self.contactos[k]
        del self.asignacion[k + 1]

    @_atomica
    def poner_freatico(self, puntos) -> None:
        self.nivel_freatico = None if puntos is None else self._ajustar_ancho(puntos)

    # ------------------------------------------------------------------ materiales y cargas
    @_atomica
    def agregar_material(self, m: MaterialDatos) -> int:
        self.materiales.append(m)
        return len(self.materiales) - 1

    @_atomica
    def modificar_material(self, i: int, campo: str, valor) -> None:
        """Cambia un campo del material i validando con las reglas del motor (gamma > 0, c >= 0, 0 <= phi < 90)."""
        if not 0 <= i < len(self.materiales):
            raise ValueError(f"el material {i + 1} no existe")
        if campo not in ("nombre", "gamma_nat", "gamma_sat", "c", "phi", "color", "trama"):
            raise ValueError(f"el material no tiene el campo {campo!r}")
        m = self.materiales[i]
        if campo == "nombre":
            valor = str(valor).strip()
            if not valor:
                raise ValueError("el nombre del material no puede estar vacío")
        elif campo == "color":
            valor = str(valor)
            if not (len(valor) == 7 and valor.startswith("#") and all(c in "0123456789abcdefABCDEF" for c in valor[1:])):
                raise ValueError(f"el color debe ser un código hexadecimal como #d9c27a (se recibió {valor!r})")
        elif campo == "trama":
            if valor not in TRAMAS:
                raise ValueError(f"la trama debe ser una de {', '.join(TRAMAS)} (se recibió {valor!r})")
        else:
            _finito(valor, nombre=campo)
            valor = float(valor)
        nuevo = MaterialDatos(**{**asdict(m), campo: valor})
        Material(nuevo.nombre, nuevo.gamma_nat, nuevo.gamma_sat, nuevo.c, nuevo.phi)    # reglas del motor
        self.materiales[i] = nuevo

    @_atomica
    def borrar_material(self, i: int) -> None:
        if not 0 <= i < len(self.materiales):
            raise ValueError(f"el material {i + 1} no existe")
        if len(self.materiales) == 1:
            raise ValueError("debe quedar al menos un material")
        if i in self.asignacion:
            e = self.asignacion.index(i) + 1
            raise ValueError(f"el material {self.materiales[i].nombre!r} lo usa el estrato {e}; asigne otro antes")
        del self.materiales[i]
        self.asignacion = [a - 1 if a > i else a for a in self.asignacion]

    @_atomica
    def asignar_material(self, estrato: int, i: int) -> None:
        if not 0 <= estrato < len(self.asignacion):
            raise ValueError(f"el estrato {estrato + 1} no existe")
        if not 0 <= i < len(self.materiales):
            raise ValueError(f"el material {i + 1} no existe")
        self.asignacion[estrato] = i

    def _dentro_del_terreno(self, x_a: float, x_b: float) -> None:
        x0, x1 = self.superficie[0][0], self.superficie[-1][0]
        if not (x0 <= x_a and x_b <= x1):
            raise ValueError(f"la carga debe quedar sobre el terreno (x entre {x0:g} y {x1:g} m)")

    @_atomica
    def agregar_carga_puntual(self, x: float, P: float, factor: float = 1.0) -> None:
        _finito(x, P, factor, nombre="los datos de la carga")
        self._dentro_del_terreno(x, x)
        self.cargas_puntuales.append({"x": float(x), "P": float(P), "factor": float(factor)})

    @_atomica
    def agregar_carga_distribuida(self, x_ini: float, x_fin: float, q: float, factor: float = 1.0) -> None:
        _finito(x_ini, x_fin, q, factor, nombre="los datos de la carga")
        if not x_ini < x_fin:
            raise ValueError("x_ini debe ser menor que x_fin")
        self._dentro_del_terreno(x_ini, x_fin)
        self.cargas_distribuidas.append({"x_ini": float(x_ini), "x_fin": float(x_fin), "q": float(q),
                                         "factor": float(factor)})

    @_atomica
    def borrar_carga_puntual(self, i: int) -> None:
        if not 0 <= i < len(self.cargas_puntuales):
            raise ValueError(f"la carga puntual {i + 1} no existe")
        del self.cargas_puntuales[i]

    @_atomica
    def borrar_carga_distribuida(self, i: int) -> None:
        if not 0 <= i < len(self.cargas_distribuidas):
            raise ValueError(f"la carga distribuida {i + 1} no existe")
        del self.cargas_distribuidas[i]

    @_atomica
    def modificar_carga(self, tipo: str, i: int, campo: str, valor: float) -> None:
        """Cambia un campo de una carga ("puntual" o "distribuida") validando con las reglas del motor."""
        lista = self.cargas_puntuales if tipo == "puntual" else self.cargas_distribuidas
        if tipo not in ("puntual", "distribuida"):
            raise ValueError(f"tipo de carga desconocido: {tipo}")
        if not 0 <= i < len(lista):
            raise ValueError(f"la carga {i + 1} no existe")
        if campo not in lista[i]:
            raise ValueError(f"la carga no tiene el campo {campo!r}")
        _finito(valor, nombre=f"{campo} de la carga")
        nueva = dict(lista[i])
        nueva[campo] = float(valor)
        if tipo == "puntual":
            CargaPuntual(nueva["x"], nueva["P"], nueva["factor"])
            self._dentro_del_terreno(nueva["x"], nueva["x"])
        else:
            CargaDistribuida(nueva["x_ini"], nueva["x_fin"], nueva["q"], nueva["factor"])
            self._dentro_del_terreno(nueva["x_ini"], nueva["x_fin"])
        lista[i] = nueva

    @_atomica
    def poner_y_fondo(self, y: float) -> None:
        _finito(y, nombre="y_fondo")
        minimo = self._minimo_y()
        if not y < minimo:
            raise ValueError(f"y_fondo debe quedar por debajo del punto más bajo del terreno y los contactos "
                             f"(y = {minimo:g} m)")
        self.y_fondo = float(y)

    @_atomica
    def poner_gamma_w(self, g: float) -> None:
        _finito(g, nombre="gamma_w")
        if not g > 0:
            raise ValueError("gamma_w debe ser mayor que 0")
        self.gamma_w = float(g)

    @_atomica
    def poner_dato(self, clave: str, valor) -> None:
        """Pone un dato general del proyecto o del documento (texto); rechaza claves desconocidas."""
        if clave not in CLAVES_DATOS:
            raise ValueError(f"dato desconocido: {clave!r}")
        self.datos[clave] = str(valor)

    # ------------------------------------------------------------------ norma, sismo y análisis
    @_atomica
    def poner_norma(self, norma: str) -> None:
        """Cambia la norma; los datos sísmicos de la norma anterior no sirven y se vacían."""
        if norma not in NORMAS:
            raise ValueError(f"norma desconocida: {norma!r}")
        if norma != self.norma:
            self.norma = norma
            self.sismo["datos"] = {}

    @_atomica
    def poner_pais(self, pais: str) -> None:
        """Cambia el país; si la norma actual no corresponde, pasa a la primera del país."""
        if pais not in NORMAS_POR_PAIS:
            raise ValueError(f"país desconocido: {pais!r}")
        self.pais = pais
        if self.norma not in NORMAS_POR_PAIS[pais]:
            self.poner_norma(NORMAS_POR_PAIS[pais][0])

    @_atomica
    def poner_sismo_dato(self, clave: str, valor) -> None:
        """Pone (o borra, con None) un dato de la norma. Valida contra los campos de la norma elegida."""
        campos = {c.clave: c for c in NORMAS[self.norma].campos()}
        if clave not in campos:
            raise ValueError(f"la norma {self.norma} no tiene el campo {clave!r}")
        if valor is None:
            self.sismo["datos"].pop(clave, None)
            return
        c = campos[clave]
        if c.tipo == "lista":
            if valor not in c.opciones:
                raise ValueError(f"{c.etiqueta} debe ser una de las opciones: {', '.join(c.opciones)}")
        else:
            _finito(valor, nombre=c.etiqueta)
            if (c.minimo is not None and valor < c.minimo) or (c.maximo is not None and valor > c.maximo):
                lo = "-inf" if c.minimo is None else f"{c.minimo:g}"
                hi = "inf" if c.maximo is None else f"{c.maximo:g}"
                raise ValueError(f"{c.etiqueta} está fuera de rango: {valor:g} no está entre {lo} y {hi}")
            valor = float(valor)
        self.sismo["datos"][clave] = valor

    # ------------------------------------------------------------------ memoria
    @_atomica
    def poner_memoria_texto(self, clave: str, valor) -> None:
        """Texto libre de la memoria: "alcance" (None = texto base del programa) u "observaciones"."""
        if clave not in TEXTOS_MEMORIA:
            raise ValueError(f"texto de memoria desconocido: {clave!r}")
        if valor is None and clave == "alcance":
            self.memoria["alcance"] = None
            return
        if not isinstance(valor, str):
            raise ValueError("el texto debe ser una cadena")
        self.memoria[clave] = valor

    @_atomica
    def poner_revisiones(self, lista) -> None:
        self.memoria["revisiones"] = _validar_revisiones(lista)

    @_atomica
    def poner_logo_cliente(self, datos: bytes | None) -> None:
        self.memoria["logo_cliente"] = None if datos is None else _preparar_imagen(datos)
        _revisar_total_imagenes(self.memoria)

    @_atomica
    def agregar_adjunto(self, datos: bytes, titulo: str) -> None:
        if not isinstance(titulo, str):
            raise ValueError("el título del adjunto debe ser texto")
        self.memoria["adjuntos"].append({**_preparar_imagen(datos), "titulo": titulo.strip()})
        _revisar_total_imagenes(self.memoria)

    def _adjunto(self, i: int) -> dict:
        if not (isinstance(i, int) and not isinstance(i, bool) and 0 <= i < len(self.memoria["adjuntos"])):
            raise ValueError(f"el adjunto {i} no existe")
        return self.memoria["adjuntos"][i]

    @_atomica
    def poner_titulo_adjunto(self, i: int, titulo: str) -> None:
        if not isinstance(titulo, str):
            raise ValueError("el título del adjunto debe ser texto")
        self._adjunto(i)["titulo"] = titulo

    @_atomica
    def mover_adjunto(self, i: int, paso: int) -> None:
        """Sube (paso -1) o baja (paso +1) un adjunto; en los extremos no hace nada."""
        self._adjunto(i)
        j = i + paso
        lista = self.memoria["adjuntos"]
        if 0 <= j < len(lista):
            lista[i], lista[j] = lista[j], lista[i]

    @_atomica
    def borrar_adjunto(self, i: int) -> None:
        self._adjunto(i)
        del self.memoria["adjuntos"][i]

    @_atomica
    def poner_unidades(self, u: str) -> None:
        """Sistema de unidades con que se muestran los datos y resultados (los valores guardados no cambian)."""
        self.unidades = _validar_unidades(u)

    @_atomica
    def poner_kv(self, kv: float) -> None:
        self.sismo = _validar_sismo({**self.sismo, "kv": kv})

    @_atomica
    def poner_analisis(self, **campos) -> None:
        """Cambia campos del análisis (modo, circulo, grilla, tangencias, n_dovelas, variante, profundidad_min,
        peso_min, refinar, metodos). None en circulo, grilla o tangencias borra el valor explícito."""
        self.analisis = _validar_analisis({**self.analisis, **campos})

    # ------------------------------------------------------------------ consulta
    def estrato_en(self, x: float, y: float) -> int | None:
        """Índice del estrato (0 = el de arriba) que contiene el punto, o None fuera del terreno o bajo y_fondo."""
        try:
            sup = Polilinea(tuple(map(tuple, self.superficie)))
            if not sup.x_min <= x <= sup.x_max or y > sup.y_en(x) or y < self.y_fondo:
                return None
            for k, c in enumerate(self.contactos):
                lin = Polilinea(tuple(map(tuple, c)))
                if y >= min(lin.y_en(x), sup.y_en(x)):
                    return k
        except ValueError:
            return None
        return len(self.contactos)


def proyecto_ejemplo() -> Proyecto:
    p = Proyecto(
        datos={**_datos_vacios(), "proyecto": "Talud de ejemplo", "calculista": "Nombre Apellido",
               "titulo_calculista": "Ing. Civil", "revisor": "Nombre Apellido"},
        superficie=[[0.0, 10.0], [12.0, 10.0], [27.0, 0.0], [45.0, 0.0]],
        contactos=[[[0.0, 6.0], [45.0, -2.0]]],
        nivel_freatico=[[0.0, 4.0], [45.0, -1.0]],
        y_fondo=-10.0,
        materiales=[MaterialDatos("Relleno", 1.80, 1.95, 1.0, 25.0, "#d9c27a", "relleno"),
                    MaterialDatos("Arcilla", 1.75, 1.90, 2.0, 20.0, "#b08a6a", "arcilla")],
        asignacion=[0, 1])
    return p


def proyecto_nuevo(unidades: str = "tonf") -> Proyecto:
    """Proyecto limpio: terreno plano de 30 m, un material y sin cargas ni nivel freático."""
    return Proyecto(
        superficie=[[0.0, 5.0], [30.0, 5.0]], y_fondo=0.0,
        materiales=[MaterialDatos("Suelo 1", 1.80, 1.90, 0.0, 30.0, "#c9b79c")],
        asignacion=[0], unidades=_validar_unidades(unidades))
