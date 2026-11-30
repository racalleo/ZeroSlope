import pytest

from taludes import formato as f


def test_fs_texto_redondea_a_tres_decimales():
    assert f.fs_texto(1.2344) == "1.234"
    assert f.fs_texto(1.5) == "1.500"
    assert f.fs_texto(0.9871) == "0.987"
    assert f.fs_texto(1.2345) in ("1.234", "1.235")      # redondeo estándar de Python sobre el valor binario


def test_fs_texto_sin_mecanismo_y_sin_resultado():
    assert f.fs_texto(1e15) == "> 100 (sin mecanismo de falla)"
    assert f.fs_texto(100.0) == "> 100 (sin mecanismo de falla)"
    assert f.fs_texto(float("inf")) == "> 100 (sin mecanismo de falla)"
    assert f.fs_texto(99.9) == "99.900"
    assert f.fs_texto(None) == "sin resultado"


def test_num_nunca_usa_notacion_cientifica_ni_menos_cero():
    assert f.num(1e-9, 3) == "0.000"
    assert f.num(-1e-9, 3) == "0.000"
    assert f.num(-2.5, 2) == "-2.50"
    assert f.num(123456.789, 3) == "123456.789"
    assert f.num(None) == "-"
    assert f.num_corto(12.5) == "12.5" and f.num_corto(3.0) == "3" and f.num_corto(0.0) == "0"


def test_kh_y_margen():
    assert f.kh_texto(0.12) == "0.1200"
    assert f.margen_texto(0.0526) == "+5.3 %"
    assert f.margen_texto(-0.3) == "-30.0 %"
    assert f.margen_texto(None) == "-"


def test_estado_color_coincide_con_las_filas_de_qtk():
    pytest.importorskip("PySide6")
    from taludes.gui.qtk import COLOR_FILA
    assert f.estado_color("cumple") == COLOR_FILA["cumple"]
    assert f.estado_color("no cumple") == COLOR_FILA["nocumple"]
    assert f.estado_color("inestable") == COLOR_FILA["nocumple"]
    assert f.estado_color("sin resultado") == COLOR_FILA["total"]
    assert f.estado_texto("no cumple") == "No cumple"


def test_a_numero():
    assert f.a_numero("0,25") == 0.25
    assert f.a_numero(" 3 ") == 3.0
    assert f.a_numero(2) == 2.0
    for malo in ("", "abc", "nan", "inf", True):
        with pytest.raises(ValueError):
            f.a_numero(malo)
