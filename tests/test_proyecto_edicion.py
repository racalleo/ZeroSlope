import pytest

from taludes.proyecto import SEP_X, MaterialDatos, proyecto_ejemplo

SUP = ("superficie",)
C1 = ("contacto", 0)
FRE = ("freatico",)


def test_linea():
    p = proyecto_ejemplo()
    assert p.linea(SUP) is p.superficie
    assert p.linea(C1) is p.contactos[0]
    assert p.linea(FRE) is p.nivel_freatico
    with pytest.raises(ValueError):
        p.linea(("contacto", 3))
    p.nivel_freatico = None
    with pytest.raises(ValueError):
        p.linea(FRE)


def test_mover_punto_interior():
    p = proyecto_ejemplo()
    p.mover_punto(SUP, 1, 13.0, 11.0)
    assert p.superficie[1] == [13.0, 11.0]


def test_mover_punto_recorta_a_vecinos():
    p = proyecto_ejemplo()
    p.mover_punto(SUP, 1, 100.0, 10.0)           # vecino derecho en x = 27
    assert p.superficie[1][0] == pytest.approx(27.0 - SEP_X)
    p.mover_punto(SUP, 2, -50.0, 0.0)            # vecino izquierdo en x = 12 (ya movido a 26.99)
    assert p.superficie[2][0] == pytest.approx(p.superficie[1][0] + SEP_X)


def test_mover_extremo_contacto_bloquea_x():
    p = proyecto_ejemplo()
    p.mover_punto(C1, 0, 5.0, 7.0)
    assert p.contactos[0][0] == [0.0, 7.0]
    p.mover_punto(FRE, 1, 1.0, -2.0)
    assert p.nivel_freatico[1] == [45.0, -2.0]


def test_mover_extremo_superficie_arrastra_extremos():
    p = proyecto_ejemplo()
    p.mover_punto(SUP, 3, 50.0, 0.0)
    assert p.superficie[-1][0] == 50.0
    assert p.contactos[0][-1] == [50.0, -2.0]
    assert p.nivel_freatico[-1] == [50.0, -1.0]
    p.mover_punto(SUP, 0, -5.0, 10.0)
    assert p.contactos[0][0] == [-5.0, 6.0]
    assert p.nivel_freatico[0] == [-5.0, 4.0]
    assert p.problemas() == []


def test_mover_extremo_superficie_choque_con_vertice():
    p = proyecto_ejemplo()
    p.contactos[0] = [[0.0, 6.0], [30.0, 3.0], [45.0, -2.0]]
    antes = p.copia()
    with pytest.raises(ValueError):
        p.mover_punto(SUP, 3, 10.0, 0.0)          # el vértice de x = 30 del contacto quedaría fuera
    assert p == antes


def test_mover_indice_invalido():
    p = proyecto_ejemplo()
    with pytest.raises(ValueError):
        p.mover_punto(SUP, 9, 1.0, 1.0)


def test_insertar_punto():
    p = proyecto_ejemplo()
    p.insertar_punto(SUP, 1, 6.0, 10.0)
    assert p.superficie[1] == [6.0, 10.0] and len(p.superficie) == 5


def test_insertar_punto_errores():
    p = proyecto_ejemplo()
    with pytest.raises(ValueError):
        p.insertar_punto(SUP, 1, 13.0, 10.0)      # x fuera de los vecinos [0, 12]
    with pytest.raises(ValueError):
        p.insertar_punto(SUP, 0, -1.0, 10.0)      # fuera del extremo
    with pytest.raises(ValueError):
        p.insertar_punto(SUP, 4, 46.0, 0.0)
    with pytest.raises(ValueError):
        p.insertar_punto(SUP, 1, 12.0, 10.0)      # igual al vecino


def test_borrar_punto():
    p = proyecto_ejemplo()
    p.borrar_punto(SUP, 1)
    assert p.superficie == [[0.0, 10.0], [27.0, 0.0], [45.0, 0.0]]


def test_borrar_punto_minimo_dos():
    p = proyecto_ejemplo()
    with pytest.raises(ValueError, match="2"):
        p.borrar_punto(C1, 0)
    with pytest.raises(ValueError, match="2"):
        p.borrar_punto(FRE, 1)
    # los extremos de una línea con más de 2 puntos tampoco se borran
    with pytest.raises(ValueError):
        p.borrar_punto(SUP, 0)


def test_poner_superficie_ajusta_extremos_y_fondo():
    p = proyecto_ejemplo()
    p.poner_superficie([[-2.0, 12.0], [20.0, -14.0], [50.0, -14.0]])
    assert p.contactos[0][0][0] == -2.0 and p.contactos[0][-1][0] == 50.0
    assert p.contactos[0][0][1] == 6.0 and p.contactos[0][-1][1] == -2.0
    assert p.nivel_freatico[0][0] == -2.0 and p.nivel_freatico[-1][0] == 50.0
    assert p.y_fondo < -14.0
    assert p.y_fondo == -16.0


def test_poner_superficie_invalida():
    p = proyecto_ejemplo()
    antes = p.copia()
    with pytest.raises(ValueError):
        p.poner_superficie([[0.0, 1.0], [0.0, 2.0]])
    with pytest.raises(ValueError):
        p.poner_superficie([[0.0, 1.0]])
    assert p == antes


def test_agregar_contacto_por_encima():
    p = proyecto_ejemplo()
    k = p.agregar_contacto([[0.0, 9.0], [45.0, 3.0]])
    assert k == 0
    assert p.asignacion == [0, 0, 1]
    assert len(p.contactos) == 2 and p.contactos[1] == [[0.0, 6.0], [45.0, -2.0]]


def test_agregar_contacto_por_debajo():
    p = proyecto_ejemplo()
    k = p.agregar_contacto([[0.0, 0.0], [45.0, -8.0]])
    assert k == 1
    assert p.asignacion == [0, 1, 1]
    assert p.problemas() == []


def test_agregar_contacto_estira_extremos():
    p = proyecto_ejemplo()
    p.agregar_contacto([[3.0, 0.0], [30.0, -5.0], [40.0, -6.0]])
    c = p.contactos[1]
    assert c[0] == [0.0, 0.0] and c[-1] == [45.0, -6.0]


def test_agregar_contacto_invalido():
    p = proyecto_ejemplo()
    antes = p.copia()
    with pytest.raises(ValueError):
        p.agregar_contacto([[0.0, 1.0]])
    assert p == antes


def test_borrar_contacto():
    p = proyecto_ejemplo()
    p.borrar_contacto(0)
    assert p.contactos == [] and p.asignacion == [0]
    with pytest.raises(ValueError):
        p.borrar_contacto(0)


def test_poner_freatico():
    p = proyecto_ejemplo()
    p.poner_freatico([[5.0, 3.0], [20.0, 2.0], [40.0, 0.0]])
    assert p.nivel_freatico[0][0] == 0.0 and p.nivel_freatico[-1][0] == 45.0
    p.poner_freatico(None)
    assert p.nivel_freatico is None
    with pytest.raises(ValueError):
        p.poner_freatico([[0.0, 1.0]])


def test_materiales():
    p = proyecto_ejemplo()
    i = p.agregar_material(MaterialDatos("Roca", 2.4, 2.5, 10.0, 40.0, "#999999"))
    assert i == 2 and len(p.materiales) == 3
    p.asignar_material(1, 2)
    assert p.asignacion == [0, 2]
    with pytest.raises(ValueError):
        p.borrar_material(2)                      # en uso
    p.borrar_material(1)                          # Arcilla no se usa: los índices posteriores bajan
    assert p.asignacion == [0, 1] and p.materiales[1].nombre == "Roca"
    with pytest.raises(ValueError):
        p.asignar_material(5, 0)
    with pytest.raises(ValueError):
        p.asignar_material(0, 9)


def test_no_borrar_ultimo_material():
    p = proyecto_ejemplo()
    p.borrar_contacto(0)
    p.borrar_material(1)
    with pytest.raises(ValueError):
        p.borrar_material(0)


def test_cargas():
    p = proyecto_ejemplo()
    p.agregar_carga_puntual(5.0, 10.0)
    p.agregar_carga_distribuida(2.0, 8.0, 5.0)
    assert p.cargas_puntuales == [{"x": 5.0, "P": 10.0, "factor": 1.0}]
    assert p.cargas_distribuidas == [{"x_ini": 2.0, "x_fin": 8.0, "q": 5.0, "factor": 1.0}]
    assert p.problemas() == []
    p.borrar_carga_puntual(0)
    p.borrar_carga_distribuida(0)
    assert p.cargas_puntuales == [] and p.cargas_distribuidas == []
    with pytest.raises(ValueError):
        p.borrar_carga_puntual(0)
    with pytest.raises(ValueError):
        p.borrar_carga_distribuida(0)


def test_estrato_en():
    p = proyecto_ejemplo()
    assert p.estrato_en(5, 8) == 0
    assert p.estrato_en(40, -5) == 1
    assert p.estrato_en(40, 5) is None
    assert p.estrato_en(5, -20) is None
    assert p.estrato_en(-3, 5) is None
    assert p.estrato_en(60, 5) is None


def test_carga_fuera_del_terreno():
    p = proyecto_ejemplo()
    with pytest.raises(ValueError, match="terreno"):
        p.agregar_carga_puntual(60.0, 10.0)
    with pytest.raises(ValueError, match="terreno"):
        p.agregar_carga_distribuida(40.0, 50.0, 5.0)
    with pytest.raises(ValueError):
        p.agregar_carga_distribuida(8.0, 2.0, 5.0)
    assert p.cargas_puntuales == [] and p.cargas_distribuidas == []


def test_modificar_carga():
    p = proyecto_ejemplo()
    p.agregar_carga_puntual(5.0, 10.0)
    p.agregar_carga_distribuida(2.0, 8.0, 5.0)
    p.modificar_carga("puntual", 0, "P", 20.0)
    p.modificar_carga("puntual", 0, "x", 6.0)
    p.modificar_carga("distribuida", 0, "q", 7.5)
    p.modificar_carga("distribuida", 0, "x_fin", 9.0)
    assert p.cargas_puntuales[0] == {"x": 6.0, "P": 20.0, "factor": 1.0}
    assert p.cargas_distribuidas[0]["x_fin"] == 9.0 and p.cargas_distribuidas[0]["q"] == 7.5
    antes = p.copia()
    for args in (("puntual", 0, "P", -1.0), ("puntual", 0, "x", 99.0), ("distribuida", 0, "x_ini", 20.0),
                 ("distribuida", 0, "q", float("nan")), ("puntual", 3, "P", 1.0), ("puntual", 0, "zz", 1.0),
                 ("otra", 0, "P", 1.0)):
        with pytest.raises(ValueError):
            p.modificar_carga(*args)
    assert p == antes


def test_poner_y_fondo_y_gamma_w():
    p = proyecto_ejemplo()
    p.poner_y_fondo(-20.0)
    assert p.y_fondo == -20.0
    with pytest.raises(ValueError, match="y_fondo"):
        p.poner_y_fondo(-2.0)          # el contacto llega a y = -2
    assert p.y_fondo == -20.0
    p.poner_gamma_w(1.02)
    assert p.gamma_w == 1.02
    with pytest.raises(ValueError):
        p.poner_gamma_w(0.0)


def test_modificar_material():
    p = proyecto_ejemplo()
    p.modificar_material(0, "c", 3.5)
    p.modificar_material(0, "phi", 30)
    p.modificar_material(0, "nombre", "  Relleno compactado ")
    p.modificar_material(0, "color", "#AABBCC")
    m = p.materiales[0]
    assert (m.c, m.phi, m.nombre, m.color) == (3.5, 30.0, "Relleno compactado", "#AABBCC")
    assert p.problemas() == []
    antes = p.copia()
    for args in ((0, "gamma_nat", 0.0), (0, "gamma_sat", -1.0), (0, "c", -0.1), (0, "phi", 90.0), (0, "phi", -1.0),
                 (0, "nombre", "  "), (0, "color", "rojo"), (9, "c", 1.0), (0, "zz", 1.0), (0, "c", float("inf"))):
        with pytest.raises(ValueError):
            p.modificar_material(*args)
    assert p == antes
