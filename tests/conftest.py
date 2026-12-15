"""Aislamiento de las pruebas: la configuración del usuario va a una carpeta temporal y el tema vuelve a claro."""

import pytest

from taludes import configuracion, perfil
from taludes.gui import tema


@pytest.fixture(scope="session", autouse=True)
def _configuracion_temporal(tmp_path_factory):
    """Ninguna prueba lee ni escribe el config.json real del usuario."""
    mp = pytest.MonkeyPatch()
    ruta = tmp_path_factory.mktemp("config") / "config_prueba.json"
    mp.setattr(configuracion, "ruta_defecto", lambda: ruta)
    yield ruta
    mp.undo()


@pytest.fixture(autouse=True)
def _tema_claro(_configuracion_temporal):
    tema.poner("claro")
    if _configuracion_temporal.exists():
        _configuracion_temporal.unlink()
    yield
    tema.poner("claro")


@pytest.fixture(scope="session", autouse=True)
def _perfil_temporal(tmp_path_factory):
    """Ninguna prueba lee ni escribe el perfil de empresa real del usuario."""
    mp = pytest.MonkeyPatch()
    carpeta = tmp_path_factory.mktemp("perfil_defecto")
    mp.setattr(perfil, "carpeta_defecto", lambda: carpeta)
    yield carpeta
    mp.undo()
