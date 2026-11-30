"""Proyecto del programa: datos del talud en forma editable (listas de listas), JSON y enlace con el motor.

Sin Qt. Unidades MKS: m, tonf (por metro de profundidad), tonf/m³, tonf/m², grados.
"""

from __future__ import annotations

import copy
import json
import math
from dataclasses import asdict, dataclass, field

from .motor.geometria import Polilinea
from .motor.modelo import CargaDistribuida, CargaPuntual, Material, Modelo

FORMATO = 1
SEP_X = 0.01                      # separación mínima en x entre vértices vecinos (m)
CLAVES_DATOS = ("proyecto", "ubicacion", "cliente", "calculista", "fecha", "notas")


@dataclass
class MaterialDatos:
    """Material de la biblioteca (editable). `color` es hex y solo sirve para el dibujo."""

    nombre: str
    gamma_nat: float
    gamma_sat: float
    c: float
    phi: float
    color: str = "#cccccc"


def _datos_vacios() -> dict:
    return {k: "" for k in CLAVES_DATOS}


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
            gamma_w=d.get("gamma_w", base.gamma_w))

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


def proyecto_ejemplo() -> Proyecto:
    p = Proyecto(
        datos={**_datos_vacios(), "proyecto": "Talud de ejemplo"},
        superficie=[[0.0, 10.0], [12.0, 10.0], [27.0, 0.0], [45.0, 0.0]],
        contactos=[[[0.0, 6.0], [45.0, -2.0]]],
        nivel_freatico=[[0.0, 4.0], [45.0, -1.0]],
        y_fondo=-10.0,
        materiales=[MaterialDatos("Relleno", 1.80, 1.95, 1.0, 25.0, "#d9c27a"),
                    MaterialDatos("Arcilla", 1.75, 1.90, 2.0, 20.0, "#b08a6a")],
        asignacion=[0, 1])
    return p
