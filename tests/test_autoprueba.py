"""Autoprueba del programa: pasos aislados, reporte y código de salida."""

import subprocess
import sys
from pathlib import Path

import pytest

from casos_geometria import ACADS_1C, proyecto_desde_modelo
from taludes import autoprueba, memoria

RAIZ = Path(__file__).resolve().parents[1]
PASOS = ["cálculo del ejemplo", "comprobación frente a referencia (ACADS 1(c))", "guardar y reabrir el proyecto",
         "figuras de la memoria", "memoria PDF", "documentos de ayuda (manual incluido)"]


def _falla():
    raise ValueError("falla de prueba")


@pytest.fixture(scope="module")
def corrida(tmp_path_factory):
    carpeta = tmp_path_factory.mktemp("autoprueba")
    pasos = autoprueba.ejecutar(str(carpeta), {"paso que falla": _falla, "paso bueno": lambda: "bien"})
    return carpeta, pasos


def test_pasos_esperados_ok(corrida):
    _, pasos = corrida
    assert [p.nombre for p in pasos[:6]] == PASOS
    for p in pasos[:6]:
        if p.nombre == "memoria PDF" and memoria.buscar_tectonic() is None:
            assert not p.ok and "Tectonic" in p.detalle           # mensaje claro, no un fallo oscuro
            continue
        assert p.ok, f"{p.nombre}: {p.detalle}"


def test_paso_que_lanza_se_registra_sin_detener_el_resto(corrida):
    _, pasos = corrida
    d = {p.nombre: p for p in pasos}
    assert not d["paso que falla"].ok and "falla de prueba" in d["paso que falla"].detalle
    assert d["paso bueno"].ok                                       # el siguiente se ejecutó


def test_reporte(corrida):
    carpeta, _ = corrida
    txt = (carpeta / "autoprueba.txt").read_text(encoding="utf-8")
    for nombre in PASOS + ["paso que falla", "paso bueno"]:
        assert nombre in txt
    assert "FALLA paso que falla" in txt
    assert "OK    paso bueno" in txt
    assert "Tectonic" in txt and "ZeroSlope" in txt and "HAY FALLAS" in txt


def test_referencia_que_se_desvia_hace_fallar(monkeypatch, tmp_path):
    monkeypatch.setattr(autoprueba, "ACADS_1C_FS_SLIDE2", 2.0)       # una referencia que el cálculo no cumple
    ref = autoprueba.ejecutar(str(tmp_path))[1]
    assert not ref.ok and "ACADS 1(c)" in ref.detalle


def test_datos_de_acads_coinciden_con_los_casos_de_prueba():
    a = autoprueba.proyecto_acads_1c()
    b = proyecto_desde_modelo(ACADS_1C["modelo"])
    pts = lambda L: [[tuple(map(float, q)) for q in c] for c in L]  # noqa: E731
    assert pts([a.superficie]) == pts([b.superficie])
    assert pts(a.contactos) == pts(b.contactos)
    assert (a.y_fondo, a.gamma_w, a.asignacion) == (b.y_fondo, b.gamma_w, b.asignacion)
    assert a.materiales == b.materiales
    assert ACADS_1C["slide2_bishop"] == autoprueba.ACADS_1C_FS_SLIDE2


def test_main_devuelve_codigo_de_salida(tmp_path):
    r = subprocess.run([sys.executable, str(RAIZ / "main.py"), "--autoprueba", str(tmp_path)], cwd=RAIZ,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    assert (tmp_path / "autoprueba.txt").exists()
    assert r.returncode == (0 if memoria.buscar_tectonic() else 1), r.stdout + r.stderr


def test_la_referencia_incluye_los_metodos_rigurosos(corrida):
    _, pasos = corrida
    ref = pasos[1]
    assert ref.ok and all(m in ref.detalle for m in ("janbu", "spencer", "mp"))
