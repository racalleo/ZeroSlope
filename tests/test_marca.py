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
    for n in ("logo_cota_cero.png", "icono.ico", "icono.png", "isotipo.png", "zeroslope.png", "zeroslope.ico"):
        assert Path(marca.ruta(n)).exists(), n


def test_ninguna_fuente_de_la_interfaz_usa_punto_medio_como_separador():
    from pathlib import Path
    import taludes.gui as gui
    for f in Path(gui.__file__).parent.glob("*.py"):
        assert " · " not in f.read_text(encoding="utf-8"), f.name
