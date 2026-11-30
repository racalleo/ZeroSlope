"""Hilo de cálculo (Qt real, sin mostrar en pantalla; nunca QT_QPA_PLATFORM=offscreen)."""

import threading

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QEventLoop, QObject, QTimer  # noqa: E402

from taludes.gui.app import crear_aplicacion  # noqa: E402
from taludes.gui.trabajo import Trabajo  # noqa: E402
from taludes.proyecto import proyecto_ejemplo  # noqa: E402


@pytest.fixture(scope="module")
def qapp():
    return crear_aplicacion()


class Receptor(QObject):
    """Receptor en el hilo principal: anota el hilo en que corre cada slot."""

    def __init__(self):
        super().__init__()
        self.progresos, self.resultado, self.error, self.hilos = [], None, None, set()
        self.bucle = QEventLoop()

    def al_progresar(self, f):
        self.progresos.append(f)
        self.hilos.add(threading.current_thread().name)
        if getattr(self, "cancelar_en", None) is not None and f >= self.cancelar_en:
            self.trabajo.cancelar()

    def al_terminar(self, r):
        self.resultado = r
        self.hilos.add(threading.current_thread().name)

    def al_fallar(self, msg):
        self.error = msg


def _correr(proyecto, cancelar_en=None):
    rec = Receptor()
    rec.cancelar_en = cancelar_en
    t = Trabajo(proyecto)
    rec.trabajo = t
    t.progreso.connect(rec.al_progresar)
    t.terminado.connect(rec.al_terminar)
    t.fallo.connect(rec.al_fallar)
    t._hilo.finished.connect(rec.bucle.quit)
    QTimer.singleShot(60000, rec.bucle.quit)          # límite de 60 s
    t.iniciar()
    rec.bucle.exec()
    assert t.esperar(5000)
    return rec


def _pequeno():
    p = proyecto_ejemplo()
    p.poner_sismo_dato("zona", "IV")
    p.poner_analisis(grilla={"x_min": 5, "x_max": 25, "y_min": 14, "y_max": 24, "nx": 4, "ny": 4},
                     tangencias={"y_min": -6, "y_max": 4, "pasos": 4}, refinar=False)
    return p


def test_trabajo_termina_con_fs(qapp):
    rec = _correr(_pequeno())
    assert rec.error is None and rec.resultado is not None
    assert not rec.resultado.cancelado
    assert rec.resultado.estatico.critico_bishop.bishop.fs > 0
    assert rec.progresos and rec.progresos[-1] == pytest.approx(1.0)
    assert rec.progresos == sorted(rec.progresos)
    assert threading.main_thread().name in rec.hilos and len(rec.hilos) == 1     # los slots corren en el hilo principal


def test_trabajo_se_cancela_a_mitad(qapp):
    p = _pequeno()                                    # grilla grande: el cálculo dura más que la entrega de señales
    p.poner_analisis(grilla={"x_min": 0, "x_max": 30, "y_min": 12, "y_max": 30, "nx": 25, "ny": 25},
                     tangencias={"y_min": -8, "y_max": 6, "pasos": 15})
    rec = _correr(p, cancelar_en=0.05)
    assert rec.resultado is not None and rec.resultado.cancelado is True
    assert rec.error is None and rec.progresos[-1] < 1.0


def test_trabajo_cancelado_antes_de_empezar(qapp):
    rec = Receptor()
    t = Trabajo(_pequeno())
    t.terminado.connect(rec.al_terminar)
    t._hilo.finished.connect(rec.bucle.quit)
    t.cancelar()
    t.iniciar()
    rec.bucle.exec()
    assert rec.resultado.cancelado is True


def test_error_de_configuracion_llega_por_fallo(qapp):
    p = _pequeno()
    p.poner_norma("Personalizada")                    # sin kh ni FS mínimos
    rec = _correr(p)
    assert rec.resultado is None and "kh" in rec.error


def test_el_hilo_trabaja_con_una_copia(qapp):
    p = _pequeno()
    t = Trabajo(p)
    p.poner_kv(0.3)
    assert t._proyecto.sismo["kv"] == 0.0
