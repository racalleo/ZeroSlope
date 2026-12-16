"""Validación de Janbu corregido, Spencer y Morgenstern-Price (búsqueda completa) frente a Slide2.

Fuente: Rocscience, RS2 Slope Stability Verification Manual, Part 1, problemas #1, #3 y #4 (círculo crítico de
Slide2; GLE de Slide2 = Morgenstern-Price con función semiseno por omisión). Se informa la diferencia; la tolerancia
no se ajusta a los resultados.
"""

import pytest
from casos_geometria import ACADS_1A, ACADS_1C, ACADS_1D
from taludes.motor import OpcionesBusqueda, buscar, grilla_propuesta

TOLERANCIA = 1.5   # %

SLIDE2 = {   # caso, kh: (Spencer, GLE, Janbu corregido)
    "1a": (ACADS_1A, 0.0, 0.986, 0.986, 0.990),
    "1c": (ACADS_1C, 0.0, 1.375, 1.374, 1.357),
    "1d": (ACADS_1D, 0.15, 0.991, 0.989, 0.965),
}


@pytest.mark.parametrize("clave", list(SLIDE2))
def test_metodos_rigurosos_frente_a_slide2(clave):
    caso, kh, spencer, gle, janbu = SLIDE2[clave]
    r = buscar(caso["modelo"], *grilla_propuesta(caso["modelo"]),
               OpcionesBusqueda(kh=kh, metodos=("spencer", "mp", "janbu")))
    for metodo, ref in (("spencer", spencer), ("mp", gle), ("janbu", janbu)):
        fs = r.critico(metodo).resultado(metodo).fs
        diferencia = (fs - ref) / ref * 100
        assert abs(diferencia) <= TOLERANCIA, f"{clave} {metodo}: FS {fs:.4f} frente a {ref} ({diferencia:+.2f} %)"
