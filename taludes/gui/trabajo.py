"""Cálculo en un hilo aparte: el hilo nunca toca widgets, solo emite señales.

Uso: crear `Trabajo(proyecto)`, conectar las señales a métodos de un QObject (los receptores deben vivir en el hilo
principal) y llamar a `iniciar()`. `cancelar()` pone una bandera que lee el callback de progreso del motor.
"""

from __future__ import annotations

from PySide6.QtCore import QObject, QThread, Signal
from PySide6.QtWidgets import QApplication

from .. import calculo
from ..proyecto import Proyecto

PASO_PROGRESO = 0.004          # no emitir señales por cambios de progreso menores


class Trabajo(QObject):
    progreso = Signal(float)           # fracción 0..1
    terminado = Signal(object)         # ResultadoCalculo (con cancelado=True si se canceló)
    fallo = Signal(str)                # mensaje en español

    def __init__(self, proyecto: Proyecto):
        super().__init__()
        self._proyecto = proyecto.copia()          # el hilo trabaja con su propia copia
        self._cancelar = False
        self._ultimo = -1.0
        self._hilo = QThread()
        self.moveToThread(self._hilo)
        self._hilo.started.connect(self._ejecutar)

    # ------------------------------------------------------------------ control (hilo principal)
    def iniciar(self) -> None:
        self._hilo.start()

    def cancelar(self) -> None:
        self._cancelar = True

    @property
    def hilo(self) -> QThread:
        return self._hilo

    @property
    def en_curso(self) -> bool:
        return self._hilo.isRunning()

    def esperar(self, ms: int = 30000) -> bool:
        """Espera a que el hilo termine (True si terminó)."""
        return self._hilo.wait(ms)

    # ------------------------------------------------------------------ hilo de cálculo
    def _al_progresar(self, fraccion: float) -> bool:
        if fraccion - self._ultimo >= PASO_PROGRESO or fraccion >= 1.0:
            self._ultimo = fraccion
            self.progreso.emit(float(fraccion))
        return not self._cancelar

    def _ejecutar(self) -> None:
        try:
            resultado = calculo.ejecutar(self._proyecto, self._al_progresar)
        except ValueError as e:
            self.fallo.emit(str(e))
        except Exception as e:                      # un error del motor no debe tumbar la aplicación
            self.fallo.emit(f"Error inesperado en el cálculo: {e}")
        else:
            self.terminado.emit(resultado)
        finally:
            self.moveToThread(QApplication.instance().thread())      # así el hilo principal puede liberarlo
            self._hilo.quit()
