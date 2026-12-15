"""Transacciones de `Documento` (ventanas de definición): un solo paso de deshacer o restaurar todo. Sin Qt."""

import pytest

from taludes.documento import LIMITE_PASOS, Documento
from taludes.proyecto import proyecto_ejemplo

CENTINELA = object()          # un "resultado" cualquiera: el documento no mira su contenido


def _carga(x):
    return lambda p: p.agregar_carga_puntual(x, 10.0)


@pytest.fixture
def doc():
    d = Documento(proyecto_ejemplo())
    d.editar("previo", _carga(3.0))
    d.editar("para rehacer", _carga(4.0))
    d.deshacer()                                    # queda un paso en rehacer
    d.modificado = False
    d.poner_resultado(CENTINELA)
    return d


def _estado(d):
    return (d.proyecto.copia(), d.nombre_deshacer, d.nombre_rehacer, len(d._deshacer), len(d._rehacer), d.resultado,
            d.resultado_desactualizado, d.modificado, d.ruta)


def test_aceptar_deja_un_solo_paso_de_deshacer(doc):
    antes = doc.proyecto.copia()
    doc.iniciar_grupo("Definir cargas")
    doc.editar("a", _carga(5.0))
    doc.editar("b", _carga(6.0))
    assert len(doc.proyecto.cargas_puntuales) == 3        # en vivo
    doc.aceptar_grupo()
    assert doc.nombre_deshacer == "Definir cargas" and len(doc._deshacer) == 2
    assert not doc.puede_rehacer and doc.modificado
    assert doc.resultado is None and doc.resultado_desactualizado
    assert doc.deshacer() and doc.proyecto == antes


def test_aceptar_sin_cambios_no_agrega_paso_ni_pierde_rehacer(doc):
    antes = _estado(doc)
    doc.iniciar_grupo("Definir")
    doc.aceptar_grupo()
    assert _estado(doc) == antes


def test_aceptar_con_cambios_revertidos_restaura_resultado_y_rehacer(doc):
    antes = _estado(doc)
    doc.iniciar_grupo("Definir")
    doc.editar("x", lambda p: p.modificar_material(0, "phi", 40.0))
    doc.editar("y", lambda p: p.modificar_material(0, "phi", 25.0))
    doc.aceptar_grupo()
    assert _estado(doc) == antes


def test_cancelar_restaura_todo(doc):
    antes = _estado(doc)
    avisos = []
    doc.suscribir(lambda: avisos.append(1))
    doc.iniciar_grupo("Definir")
    doc.editar("a", _carga(5.0))
    doc.editar("b", lambda p: p.modificar_material(0, "phi", 40.0))
    avisos.clear()
    doc.cancelar_grupo()
    assert _estado(doc) == antes and avisos == [1]


def test_cancelar_sin_cambios_no_avisa(doc):
    avisos = []
    doc.iniciar_grupo("Definir")
    doc.suscribir(lambda: avisos.append(1))
    doc.cancelar_grupo()
    assert avisos == [] and not doc.en_grupo


def test_cambios_solo_de_presentacion_conservan_el_resultado(doc):
    doc.iniciar_grupo("Definir")
    doc.editar("t", lambda p: p.poner_dato("cliente", "X"))
    doc.aceptar_grupo()
    assert doc.resultado is CENTINELA and not doc.resultado_desactualizado
    assert doc.nombre_deshacer == "Definir"


def test_presentacion_despues_de_revertir_un_dato_de_calculo_conserva_el_resultado(doc):
    doc.iniciar_grupo("Definir")
    doc.editar("x", lambda p: p.modificar_material(0, "phi", 40.0))
    doc.editar("y", lambda p: p.modificar_material(0, "phi", 25.0))
    doc.editar("t", lambda p: p.poner_dato("cliente", "X"))
    doc.aceptar_grupo()
    assert doc.resultado is CENTINELA and not doc.resultado_desactualizado


def test_sin_grupos_anidados(doc):
    doc.iniciar_grupo("uno")
    with pytest.raises(RuntimeError):
        doc.iniciar_grupo("dos")


def test_cerrar_sin_grupo_no_hace_nada(doc):
    antes = _estado(doc)
    doc.aceptar_grupo()
    doc.cancelar_grupo()
    assert _estado(doc) == antes


def test_deshacer_y_rehacer_bloqueados_dentro_del_grupo(doc):
    doc.iniciar_grupo("Definir")
    assert not doc.puede_deshacer and not doc.puede_rehacer
    assert not doc.deshacer() and not doc.rehacer()
    doc.cancelar_grupo()
    assert doc.puede_deshacer and doc.puede_rehacer


def test_guardar_dentro_del_grupo_y_cancelar_queda_marcado_como_modificado(doc, tmp_path):
    doc.iniciar_grupo("Definir")
    doc.editar("a", _carga(5.0))
    doc.guardar(str(tmp_path / "x.talud"))
    doc.cancelar_grupo()
    assert doc.ruta == str(tmp_path / "x.talud")          # el archivo existe: se conserva su ruta...
    assert doc.modificado                                 # ...pero no coincide con lo que hay en pantalla


def test_nuevo_descarta_el_grupo(doc):
    doc.iniciar_grupo("Definir")
    doc.nuevo()
    assert not doc.en_grupo


def test_el_limite_de_pasos_se_respeta(doc):
    for i in range(LIMITE_PASOS + 5):
        doc.editar(f"e{i}", lambda p, i=i: p.poner_dato("cliente", str(i)))
    doc.iniciar_grupo("Definir")
    doc.editar("a", _carga(5.0))
    doc.aceptar_grupo()
    assert len(doc._deshacer) == LIMITE_PASOS
