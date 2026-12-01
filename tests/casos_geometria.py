"""Modelos de validación de la fase 2 (kN, kPa, kN/m³, m; gamma_w = 9.81; el FS es adimensional).

Fuente: Rocscience, RS2 Slope Stability Verification Manual, Part 1, problemas #1, #3, #4 y #17.
"""

from taludes.motor import Material, Modelo, Polilinea

_SUP_ACADS = Polilinea(((20, 25), (30, 25), (50, 35), (70, 35)))
_CONTACTO_A = Polilinea(((20, 25), (30, 25), (40, 27), (50, 29), (54, 31), (70, 31)))
_CONTACTO_B = Polilinea(((20, 25), (30, 25), (40, 27), (52, 24), (70, 24)))

ACADS_1A = {
    "modelo": Modelo(_SUP_ACADS, (Material("suelo", 20.0, 20.0, 3.0, 19.6),), y_fondo=20.0, gamma_w=9.81),
    "kh": 0.0,
    "slide2_bishop": 0.987,
    "referee": 1.00,
}


def _modelo_1c() -> Modelo:
    return Modelo(
        _SUP_ACADS,
        (Material("suelo 1", 19.5, 19.5, 0.0, 38.0),
         Material("suelo 2", 19.5, 19.5, 5.3, 23.0),
         Material("suelo 3", 19.5, 19.5, 7.2, 20.0)),
        y_fondo=20.0, contactos=(_CONTACTO_A, _CONTACTO_B), gamma_w=9.81)


ACADS_1C = {"modelo": _modelo_1c(), "kh": 0.0, "slide2_bishop": 1.405, "referee": 1.39}
ACADS_1D = {"modelo": _modelo_1c(), "kh": 0.15, "slide2_bishop": 1.015, "referee": 1.00}

YAMAGAMI = {
    "modelo": Modelo(Polilinea(((0, 5), (5, 5), (15, 10), (25, 10))),
                     (Material("suelo", 17.64, 17.64, 9.8, 10.0),), y_fondo=0.0, gamma_w=9.81),
    "kh": 0.0,
    "slide2_bishop": 1.344,
    "slide2_ordinario": 1.278,
    "yamagami_bishop": 1.348,
    "yamagami_ordinario": 1.282,
}


def proyecto_desde_modelo(modelo: Modelo, **campos):
    """Proyecto equivalente a un `Modelo` del motor (un material por estrato; las unidades no se convierten)."""
    from taludes.proyecto import MaterialDatos, Proyecto
    mats = [MaterialDatos(m.nombre, m.gamma_nat, m.gamma_sat, m.c, m.phi) for m in modelo.materiales]
    return Proyecto(
        superficie=[list(p) for p in modelo.superficie.puntos],
        contactos=[[list(p) for p in c.puntos] for c in modelo.contactos],
        nivel_freatico=([list(p) for p in modelo.nivel_freatico.puntos] if modelo.nivel_freatico is not None
                        else None),
        y_fondo=modelo.y_fondo, materiales=mats, asignacion=list(range(len(mats))), gamma_w=modelo.gamma_w,
        **campos)
