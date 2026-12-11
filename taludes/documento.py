"""Documento: el proyecto abierto, con deshacer/rehacer, observadores y control de cambios. Sin Qt."""

from __future__ import annotations

import dataclasses
import traceback
from typing import Callable

from .proyecto import Proyecto, proyecto_nuevo

LIMITE_PASOS = 100


class Documento:
    def __init__(self, proyecto: Proyecto | None = None):
        self.proyecto: Proyecto = proyecto if proyecto is not None else proyecto_nuevo()
        self.ruta: str | None = None
        self.modificado = False
        self._deshacer: list[tuple[str, Proyecto]] = []     # (descripción, estado anterior)
        self._rehacer: list[tuple[str, Proyecto]] = []      # (descripción, estado posterior)
        self._fusionable = False                            # la última operación fue editar(..., fusionar=True)
        self._observadores: list[Callable[[], None]] = []
        self.resultado = None          # ResultadoCalculo vigente; no se guarda en el archivo y se invalida al editar
        self.resultado_desactualizado = False      # había un resultado y un cambio lo invalidó

    # ------------------------------------------------------------------ observadores
    def suscribir(self, fn: Callable[[], None]) -> Callable[[], None]:
        self._observadores.append(fn)
        return fn

    def desuscribir(self, fn: Callable[[], None]) -> None:
        if fn in self._observadores:
            self._observadores.remove(fn)

    def _notificar(self) -> None:
        for fn in list(self._observadores):
            try:
                fn()
            except Exception:                    # un observador defectuoso no debe romper a los demás
                traceback.print_exc()

    # ------------------------------------------------------------------ edición
    def _poner(self, estado: Proyecto) -> None:
        """Reemplaza el contenido del proyecto (conserva el mismo objeto)."""
        self.proyecto.__dict__.clear()
        self.proyecto.__dict__.update(estado.copia().__dict__)

    def editar(self, descripcion: str, fn: Callable[[Proyecto], None], fusionar: bool = False) -> None:
        antes = self.proyecto.copia()
        try:
            fn(self.proyecto)
        except Exception:
            self._poner(antes)
            raise
        if self.proyecto == antes:
            return
        if fusionar and self._fusionable and self._deshacer and self._deshacer[-1][0] == descripcion:
            pass                                  # el arrastre sigue: se conserva el estado previo al primer movimiento
        else:
            self._deshacer.append((descripcion, antes))
            del self._deshacer[:-LIMITE_PASOS]
        self._fusionable = fusionar
        self._rehacer.clear()
        self.modificado = True
        solo_presentacion = dataclasses.replace(antes, datos=self.proyecto.datos, unidades=self.proyecto.unidades,
                                                memoria=self.proyecto.memoria)
        if not solo_presentacion == self.proyecto:
            self._invalidar_resultado()           # cambiar solo textos, memoria o el sistema de unidades no invalida
        self._notificar()

    def poner_resultado(self, resultado) -> None:
        """Asigna el resultado del cálculo (o None) y avisa a los observadores; no marca el documento como modificado."""
        self.resultado = resultado
        self.resultado_desactualizado = False
        self._notificar()

    def _invalidar_resultado(self) -> None:
        if self.resultado is not None:
            self.resultado_desactualizado = True
        self.resultado = None

    def cortar_fusion(self) -> None:
        """Termina un arrastre: la próxima edición fusionable abre un paso nuevo de deshacer."""
        self._fusionable = False

    def deshacer(self) -> bool:
        if not self._deshacer:
            return False
        descripcion, anterior = self._deshacer.pop()
        self._rehacer.append((descripcion, self.proyecto.copia()))
        self._poner(anterior)
        self._fusionable = False
        self.modificado = True
        self._invalidar_resultado()
        self._notificar()
        return True

    def rehacer(self) -> bool:
        if not self._rehacer:
            return False
        descripcion, posterior = self._rehacer.pop()
        self._deshacer.append((descripcion, self.proyecto.copia()))
        self._poner(posterior)
        self._fusionable = False
        self.modificado = True
        self._invalidar_resultado()
        self._notificar()
        return True

    @property
    def puede_deshacer(self) -> bool:
        return bool(self._deshacer)

    @property
    def puede_rehacer(self) -> bool:
        return bool(self._rehacer)

    @property
    def nombre_deshacer(self) -> str | None:
        return self._deshacer[-1][0] if self._deshacer else None

    @property
    def nombre_rehacer(self) -> str | None:
        return self._rehacer[-1][0] if self._rehacer else None

    # ------------------------------------------------------------------ archivo
    def _reiniciar(self, proyecto: Proyecto, ruta: str | None) -> None:
        self.proyecto = proyecto
        self.ruta = ruta
        self.modificado = False
        self._deshacer.clear()
        self._rehacer.clear()
        self._fusionable = False
        self.resultado = None
        self.resultado_desactualizado = False
        self._notificar()

    def nuevo(self, unidades: str = "tonf") -> None:
        self._reiniciar(proyecto_nuevo(unidades), None)

    def abrir(self, ruta: str) -> None:
        self._reiniciar(Proyecto.abrir(ruta), ruta)

    def guardar(self, ruta: str | None = None) -> None:
        destino = ruta or self.ruta
        if not destino:
            raise ValueError("el proyecto no tiene archivo: use Guardar como")
        self.proyecto.guardar(destino)
        self.ruta = destino
        self.modificado = False
        self._notificar()
