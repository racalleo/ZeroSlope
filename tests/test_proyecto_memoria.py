import base64
import io
import json

import pytest
from PIL import Image

from taludes import proyecto as P
from taludes.documento import Documento
from taludes.proyecto import Proyecto, proyecto_ejemplo, proyecto_nuevo


def png(tam=(200, 100), color=(200, 30, 30)) -> bytes:
    b = io.BytesIO()
    Image.new("RGB", tam, color).save(b, format="PNG")
    return b.getvalue()


def jpg(tam=(200, 100)) -> bytes:
    b = io.BytesIO()
    Image.new("RGB", tam, (10, 120, 10)).save(b, format="JPEG")
    return b.getvalue()


def ruido(tam) -> bytes:
    """PNG poco comprimible (pesa mucho)."""
    b = io.BytesIO()
    Image.frombytes("RGB", tam, __import__("os").urandom(tam[0] * tam[1] * 3)).save(b, format="PNG")
    return b.getvalue()


def test_valores_por_omision():
    m = proyecto_nuevo().memoria
    assert m == {"alcance": None, "observaciones": "", "revisiones": [], "logo_cliente": None, "adjuntos": []}


def test_talud_antiguo_sin_memoria():
    d = proyecto_nuevo().a_dict()
    del d["memoria"]
    assert Proyecto.desde_dict(d).memoria == proyecto_nuevo().memoria


def test_ida_y_vuelta_con_logo_y_adjuntos(tmp_path):
    p = proyecto_nuevo()
    p.poner_memoria_texto("alcance", "Texto propio")
    p.poner_memoria_texto("observaciones", "Obs")
    p.poner_revisiones([{"rev": "A", "fecha": "01/01/2027", "elaboro": "X", "descripcion": "Y"}])
    p.poner_logo_cliente(png())
    p.agregar_adjunto(png(), "Plano")
    p.agregar_adjunto(jpg(), "Foto")
    ruta = str(tmp_path / "a.talud")
    p.guardar(ruta)
    q = Proyecto.abrir(ruta)
    assert q == p and q.memoria["adjuntos"][1]["formato"] == "jpeg" and q.memoria["adjuntos"][0]["formato"] == "png"


def test_imagen_se_reduce_a_1600():
    p = proyecto_nuevo()
    p.agregar_adjunto(png((3200, 800)), "Grande")
    datos = base64.b64decode(p.memoria["adjuntos"][0]["datos"])
    assert Image.open(io.BytesIO(datos)).size == (1600, 400)


def test_imagen_invalida_y_vacia():
    p = proyecto_nuevo()
    for malo in (b"hola", b""):
        with pytest.raises(ValueError, match="imagen"):
            p.agregar_adjunto(malo, "x")
        with pytest.raises(ValueError, match="imagen"):
            p.poner_logo_cliente(malo)
    assert p.memoria["adjuntos"] == [] and p.memoria["logo_cliente"] is None


def test_limite_8mb_atomico():
    p = proyecto_nuevo()
    p.agregar_adjunto(ruido((1000, 1000)), "a")   # ~3 MB cada una
    p.agregar_adjunto(ruido((1000, 1000)), "b")
    antes = p.copia()
    with pytest.raises(ValueError, match="8 MB"):
        p.agregar_adjunto(ruido((1000, 1000)), "c")
    assert p == antes


def test_limite_revisiones():
    p = proyecto_nuevo()
    fila = {"rev": "0", "fecha": "", "elaboro": "", "descripcion": ""}
    p.poner_revisiones([fila] * 12)
    with pytest.raises(ValueError, match="12"):
        p.poner_revisiones([fila] * 13)
    assert len(p.memoria["revisiones"]) == 12
    with pytest.raises(ValueError):
        p.poner_revisiones([{"rev": 5}])
    with pytest.raises(ValueError):
        p.poner_revisiones([{"otro": "x"}])
    assert len(p.memoria["revisiones"]) == 12


def test_textos():
    p = proyecto_nuevo()
    p.poner_memoria_texto("alcance", "a")
    p.poner_memoria_texto("alcance", None)
    assert p.memoria["alcance"] is None
    with pytest.raises(ValueError):
        p.poner_memoria_texto("otro", "x")
    with pytest.raises(ValueError):
        p.poner_memoria_texto("observaciones", None)
    with pytest.raises(ValueError):
        p.poner_memoria_texto("observaciones", 5)


def test_adjuntos_operaciones():
    p = proyecto_nuevo()
    for t in "abc":
        p.agregar_adjunto(png(), t)
    p.poner_titulo_adjunto(0, "uno")
    p.mover_adjunto(0, 1)
    assert [a["titulo"] for a in p.memoria["adjuntos"]] == ["b", "uno", "c"]
    p.mover_adjunto(2, 1)      # extremo: no hace nada
    assert [a["titulo"] for a in p.memoria["adjuntos"]] == ["b", "uno", "c"]
    p.borrar_adjunto(1)
    assert [a["titulo"] for a in p.memoria["adjuntos"]] == ["b", "c"]
    for f in (lambda: p.borrar_adjunto(5), lambda: p.poner_titulo_adjunto(-1, "x"), lambda: p.mover_adjunto(9, 1)):
        with pytest.raises(ValueError, match="no existe"):
            f()
    assert len(p.memoria["adjuntos"]) == 2
    p.poner_logo_cliente(jpg())
    assert p.memoria["logo_cliente"]["formato"] == "jpeg"
    p.poner_logo_cliente(None)
    assert p.memoria["logo_cliente"] is None


def test_archivo_con_memoria_danada():
    d = proyecto_nuevo().a_dict()
    d["memoria"] = {"adjuntos": [{"formato": "png", "datos": "!!!", "titulo": "x"}]}
    with pytest.raises(ValueError):
        Proyecto.desde_dict(d)
    d["memoria"] = {"desconocido": 1}
    with pytest.raises(ValueError):
        Proyecto.desde_dict(d)


def test_editar_memoria_no_invalida_y_deshacer():
    doc = Documento(proyecto_ejemplo())
    doc.resultado = object()
    doc.editar("texto", lambda p: p.poner_memoria_texto("observaciones", "hola"))
    assert doc.resultado is not None and not doc.resultado_desactualizado
    doc.editar("adjunto", lambda p: p.agregar_adjunto(png(), "x"))
    assert doc.resultado is not None
    assert doc.deshacer() and doc.proyecto.memoria["adjuntos"] == []
    assert doc.rehacer() and len(doc.proyecto.memoria["adjuntos"]) == 1


def test_ejemplo_con_nombres_nuevos():
    d = proyecto_ejemplo().datos
    assert d["calculista"] == "Nombre Apellido" and d["titulo_calculista"] == "Ing. Civil" and d["revisor"] == "Nombre Apellido"
