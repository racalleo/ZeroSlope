import pytest

from taludes.documento import Documento
from taludes.proyecto import proyecto_ejemplo

SUP = ("superficie",)


def doc():
    return Documento(proyecto_ejemplo())


def test_deshacer_rehacer_restauran_estado_exacto():
    d = doc()
    inicial = d.proyecto.a_dict()
    d.editar("Mover punto", lambda p: p.mover_punto(SUP, 1, 10.0, 12.0))
    editado = d.proyecto.a_dict()
    assert editado != inicial
    assert d.puede_deshacer and not d.puede_rehacer
    assert d.deshacer() is True
    assert d.proyecto.a_dict() == inicial
    assert d.puede_rehacer
    assert d.rehacer() is True
    assert d.proyecto.a_dict() == editado
    assert d.deshacer()
    assert not d.deshacer()


def test_editar_que_lanza_no_cambia_ni_apila():
    d = doc()
    inicial = d.proyecto.a_dict()
    with pytest.raises(ValueError):
        d.editar("Mal", lambda p: (p.mover_punto(SUP, 1, 10.0, 12.0), p.borrar_punto(SUP, 0)))
    assert d.proyecto.a_dict() == inicial
    assert not d.puede_deshacer and not d.modificado


def test_editar_que_lanza_a_medias_restaura_aunque_no_sea_atomica():
    d = doc()
    inicial = d.proyecto.a_dict()

    def mala(p):
        p.y_fondo = -99.0
        raise RuntimeError("falla a medias")

    with pytest.raises(RuntimeError):
        d.editar("Mala", mala)
    assert d.proyecto.a_dict() == inicial


def test_fusionar_junta_movimientos():
    d = doc()
    inicial = d.proyecto.a_dict()
    for k in range(5):
        d.editar("Mover punto", lambda p, k=k: p.mover_punto(SUP, 1, 5.0 + k, 10.0), fusionar=True)
    assert d.proyecto.superficie[1][0] == 9.0
    assert d.deshacer()
    assert d.proyecto.a_dict() == inicial
    assert not d.puede_deshacer


def test_fusionar_no_cruza_otra_operacion():
    d = doc()
    d.editar("Mover punto", lambda p: p.mover_punto(SUP, 1, 5.0, 10.0), fusionar=True)
    d.editar("Otra", lambda p: p.agregar_carga_puntual(3.0, 10.0))
    d.editar("Mover punto", lambda p: p.mover_punto(SUP, 1, 6.0, 10.0), fusionar=True)
    n = 0
    while d.deshacer():
        n += 1
    assert n == 3


def test_fusionar_no_cruza_deshacer():
    d = doc()
    d.editar("Mover punto", lambda p: p.mover_punto(SUP, 1, 5.0, 10.0), fusionar=True)
    d.editar("Mover punto", lambda p: p.mover_punto(SUP, 1, 6.0, 10.0))
    d.deshacer()
    d.editar("Mover punto", lambda p: p.mover_punto(SUP, 1, 7.0, 10.0), fusionar=True)
    n = 0
    while d.deshacer():
        n += 1
    assert n == 2


def test_rehacer_se_vacia_con_edicion_nueva():
    d = doc()
    d.editar("A", lambda p: p.agregar_carga_puntual(3.0, 10.0))
    d.deshacer()
    assert d.puede_rehacer
    d.editar("B", lambda p: p.agregar_carga_puntual(4.0, 10.0))
    assert not d.puede_rehacer


def test_edicion_sin_cambio_no_apila():
    d = doc()
    llamadas = []
    d.suscribir(lambda: llamadas.append(1))
    d.editar("Nada", lambda p: None)
    assert not d.puede_deshacer and not d.modificado and not llamadas


def test_nombre_deshacer():
    d = doc()
    assert d.nombre_deshacer is None
    d.editar("Agregar carga", lambda p: p.agregar_carga_puntual(3.0, 10.0))
    assert d.nombre_deshacer == "Agregar carga"
    d.deshacer()
    assert d.nombre_rehacer == "Agregar carga"


def test_limite_de_100_pasos():
    d = doc()
    for k in range(120):
        d.editar("Carga", lambda p, k=k: p.agregar_carga_puntual(1.0 + k * 0.1, 1.0))
    n = 0
    while d.deshacer():
        n += 1
    assert n == 100


def test_modificado_y_guardar(tmp_path):
    d = doc()
    assert not d.modificado
    d.editar("A", lambda p: p.agregar_carga_puntual(3.0, 10.0))
    assert d.modificado
    with pytest.raises(ValueError):
        d.guardar()                                # sin ruta
    ruta = str(tmp_path / "t.talud")
    d.guardar(ruta)
    assert not d.modificado and d.ruta == ruta
    d.editar("B", lambda p: p.agregar_carga_puntual(4.0, 10.0))
    assert d.modificado
    d.guardar()                                    # usa la ruta actual
    assert not d.modificado


def test_abrir_limpia_historial(tmp_path):
    d = doc()
    ruta = str(tmp_path / "t.talud")
    d.guardar(ruta)
    d.editar("A", lambda p: p.agregar_carga_puntual(3.0, 10.0))
    d.abrir(ruta)
    assert d.proyecto.cargas_puntuales == []
    assert not d.puede_deshacer and not d.modificado and d.ruta == ruta


def test_nuevo_proyecto_limpio():
    d = doc()
    d.editar("A", lambda p: p.agregar_carga_puntual(3.0, 10.0))
    d.nuevo()
    p = d.proyecto
    assert p.superficie == [[0, 5], [30, 5]] and p.contactos == [] and p.nivel_freatico is None
    assert len(p.materiales) == 1
    m = p.materiales[0]
    assert (m.nombre, m.gamma_nat, m.gamma_sat, m.c, m.phi) == ("Suelo 1", 1.80, 1.90, 0, 30)
    assert p.y_fondo == 0 and p.asignacion == [0] and p.problemas() == []
    assert not d.puede_deshacer and not d.modificado and d.ruta is None


def test_observadores():
    d = doc()
    llamadas = []

    def f():
        llamadas.append(1)

    d.suscribir(f)
    d.editar("A", lambda p: p.agregar_carga_puntual(3.0, 10.0))
    assert len(llamadas) == 1
    d.deshacer()
    d.rehacer()
    d.nuevo()
    assert len(llamadas) == 4
    d.desuscribir(f)
    d.editar("B", lambda p: p.agregar_carga_puntual(3.0, 10.0))
    assert len(llamadas) == 4


def test_un_observador_que_falla_no_rompe_a_los_demas():
    d = doc()
    vistos = []
    d.suscribir(lambda: 1 / 0)
    d.suscribir(lambda: vistos.append(1))
    d.editar("A", lambda p: p.agregar_carga_puntual(3.0, 10.0))
    assert vistos == [1]


def test_cortar_fusion_separa_arrastres():
    d = doc()
    d.editar("Mover punto", lambda p: p.mover_punto(SUP, 1, 5.0, 10.0), fusionar=True)
    d.editar("Mover punto", lambda p: p.mover_punto(SUP, 1, 6.0, 10.0), fusionar=True)
    d.cortar_fusion()
    d.editar("Mover punto", lambda p: p.mover_punto(SUP, 1, 7.0, 10.0), fusionar=True)
    n = 0
    while d.deshacer():
        n += 1
    assert n == 2


# ------------------------------------------------------------------ resultado (fase 6)
def _con_resultado():
    d = doc()
    avisos = []
    d.suscribir(lambda: avisos.append(1))
    d.poner_resultado("R")
    return d, avisos


def test_poner_resultado_asigna_notifica_y_no_marca_modificado():
    d, avisos = _con_resultado()
    assert d.resultado == "R" and len(avisos) == 1 and not d.modificado


def test_resultado_se_invalida_al_editar():
    d, avisos = _con_resultado()
    d.editar("Mover punto", lambda p: p.mover_punto(SUP, 1, 10.0, 12.0))
    assert d.resultado is None and len(avisos) == 2


def test_editar_sin_cambios_no_invalida():
    d, _ = _con_resultado()
    d.editar("Nada", lambda p: None)
    assert d.resultado == "R"


def test_editar_que_lanza_no_invalida():
    d, _ = _con_resultado()
    with pytest.raises(ValueError):
        d.editar("Mal", lambda p: p.borrar_punto(SUP, 0))
    assert d.resultado == "R"


def test_resultado_se_invalida_al_deshacer_y_rehacer():
    d = doc()
    d.editar("Mover punto", lambda p: p.mover_punto(SUP, 1, 10.0, 12.0))
    d.poner_resultado("R")
    d.deshacer()
    assert d.resultado is None
    d.poner_resultado("R")
    d.rehacer()
    assert d.resultado is None


def test_resultado_se_invalida_al_crear_nuevo_y_abrir(tmp_path):
    d = doc()
    ruta = str(tmp_path / "a.talud")
    d.guardar(ruta)
    d.poner_resultado("R")
    d.guardar()                                   # guardar no invalida
    assert d.resultado == "R"
    d.abrir(ruta)
    assert d.resultado is None
    d.poner_resultado("R")
    d.nuevo()
    assert d.resultado is None


def test_resultado_desactualizado_distingue_invalidado_de_inexistente():
    d = doc()
    assert d.resultado is None and not d.resultado_desactualizado
    d.poner_resultado("R")
    assert not d.resultado_desactualizado
    d.editar("Mover punto", lambda p: p.mover_punto(SUP, 1, 10.0, 12.0))
    assert d.resultado is None and d.resultado_desactualizado
    d.poner_resultado("R")
    assert not d.resultado_desactualizado
    d.nuevo()
    assert not d.resultado_desactualizado


def test_editar_solo_los_datos_no_invalida_el_resultado():
    d, _ = _con_resultado()
    d.editar("Editar revisor", lambda p: p.poner_dato("revisor", "Ing. X"))
    assert d.resultado == "R" and not d.resultado_desactualizado and d.modificado
    d.editar("Mover punto", lambda p: p.mover_punto(SUP, 1, 10.0, 12.0))
    assert d.resultado is None
