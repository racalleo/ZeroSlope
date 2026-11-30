from taludes import version


def test_version_basica():
    assert version.PRODUCTO == "ZeroSlope"
    assert version.EXTENSION == ".talud"
    assert version.EMPRESA == "COTA CERO INGENIERÍA"
