import pytest

pytest.importorskip("PySide6")


def test_derechos_sin_separador_punto_medio():
    from taludes.gui import marca
    d = marca.derechos()
    assert "COTA CERO INGENIERÍA" in d
    assert " · " not in d
    assert "Todos los derechos reservados" in d


def test_recursos_existen():
    from pathlib import Path
    from taludes.gui import marca
    for n in ("logo_cota_cero.png", "icono.ico", "icono.png", "isotipo.png", "marca_agua.png"):
        assert Path(marca.ruta(n)).exists(), n
