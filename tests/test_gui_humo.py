"""Pruebas de humo de la interfaz (Qt real, sin mostrar en pantalla; nunca QT_QPA_PLATFORM=offscreen)."""

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QEvent, Qt  # noqa: E402

from taludes.documento import Documento  # noqa: E402
from taludes.gui.app import App, crear_aplicacion  # noqa: E402
from taludes.proyecto import proyecto_ejemplo  # noqa: E402

SUP = ("superficie",)


@pytest.fixture(scope="session")
def qapp():
    return crear_aplicacion()


@pytest.fixture
def ventana(qapp):
    w = App(Documento(proyecto_ejemplo()))
    w.aperturas_datos = []
    w._mostrar_datos = lambda: w.aperturas_datos.append(1)         # nunca abrir el diálogo modal de verdad
    w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    w.show()
    qapp.processEvents()
    yield w
    w._preguntar = lambda *a, **k: True
    w.close()
    w.deleteLater()
    qapp.sendPostedEvents(None, QEvent.Type.DeferredDelete)       # no acumular ventanas entre pruebas
    qapp.processEvents()


def _menu(ventana, titulo):
    return next(a.menu() for a in ventana.menuBar().actions() if a.text().replace("&", "") == titulo)


def _textos(menu):
    return [a.text().split("\t")[0] for a in menu.actions() if not a.isSeparator()]


def test_ventana_menus_sin_editar_y_tres_modos(ventana):
    nombres = [a.text().replace("&", "") for a in ventana.menuBar().actions()]
    assert nombres == ["Archivo", "Definir", "Dibujar", "Analizar", "Resultados", "Memoria", "Ver", "Ayuda"]
    assert ventana.windowTitle() == "ZeroSlope - Sin título"
    assert list(ventana.botones_modo) == ["modelo", "analisis", "resultados"]
    assert ventana.modo == "modelo" and ventana.botones_modo["modelo"].isChecked()
    assert ventana.minimumSize().width() == 1100 and ventana.minimumSize().height() == 680


def test_cada_menu_tiene_sus_acciones(ventana):
    assert _textos(_menu(ventana, "Archivo")) == ["Nuevo", "Abrir...", "Datos del proyecto...", "Guardar",
                                                  "Guardar como...", "Salir"]
    assert _textos(_menu(ventana, "Definir")) == ["Materiales...", "Estratos (asignación)...", "Norma y sismo...",
                                                  "Cargas...", "Modelo (y_fondo, γw)..."]
    assert _textos(_menu(ventana, "Dibujar")) == ["Seleccionar", "Superficie", "Contacto", "Nivel freático",
                                                  "Carga puntual", "Carga distribuida", "Borrar", "Ajustar a grilla"]
    assert _textos(_menu(ventana, "Analizar")) == ["Opciones de análisis", "Proponer grilla", "Calcular",
                                                   "Cancelar cálculo"]
    assert _textos(_menu(ventana, "Resultados")) == ["Mostrar modelo", "Círculo crítico", "Mapa de FS", "Resumen",
                                                     "Tabla de dovelas...", "Guardar imagen..."]
    assert _textos(_menu(ventana, "Memoria")) == ["Generar memoria...", "Perfil de empresa..."]
    assert _textos(_menu(ventana, "Ver")) == ["Acercar", "Alejar", "Ajustar vista", "Tema", "Unidades", "Explorador",
                                              "Panel derecho"]


def test_atajos_sin_menu_editar_y_tooltips(ventana):
    atajos = {c: a.shortcut().toString() for c, a in ventana.acciones.items() if not a.shortcut().isEmpty()}
    for clave, tecla in (("deshacer", "Ctrl+Z"), ("rehacer", "Ctrl+Y"), ("calcular", "F5"), ("materiales", "Ctrl+M"),
                         ("datos", "Ctrl+D"), ("guardar", "Ctrl+S")):
        assert atajos[clave] == tecla
        assert ventana.acciones[clave] in ventana.actions()          # el atajo funciona sin menú
    assert ventana.acciones["calcular"].toolTip() == "Calcular (F5)"
    assert ventana.acciones["seleccionar"].toolTip() == "Seleccionar (Esc)"
    for clave, a in ventana.acciones.items():
        assert not a.toolTip().endswith("..."), clave
    barra = [a for a in ventana.barra_iconos.actions() if a in ventana.acciones.values()]
    assert all(not a.icon().isNull() for a in barra) and len(barra) == 15


def test_conmutador_de_modo_y_barra_de_dibujo(ventana):
    ventana.botones_modo["analisis"].click()
    assert ventana.modo == "analisis" and ventana.lienzo_actual() is ventana.panel_analisis.lienzo
    assert ventana.pila_panel.currentWidget() is ventana.panel_analisis
    assert not ventana.acciones["superficie"].isEnabled() and not ventana.acciones["borrar"].isEnabled()
    ventana.acciones["ver_modelo"].trigger()
    assert ventana.modo == "modelo" and ventana.lienzo_actual() is ventana.lienzo_modelo
    assert ventana.acciones["superficie"].isEnabled()
    ventana.acciones["superficie"].trigger()
    assert ventana.lienzo_modelo.herramienta == "superficie"
    assert "Enter" in ventana.etiqueta_ayuda.completo
    ventana.acciones["opciones"].trigger()
    assert ventana.modo == "analisis" and "grilla" in ventana.etiqueta_ayuda.completo


def test_dibujar_ajuste_a_grilla_sincronizado(ventana):
    assert ventana.acciones["grilla"].isChecked() and ventana.controles.casilla.isChecked()
    ventana.acciones["grilla"].trigger()
    assert not ventana.controles.casilla.isChecked()
    assert not ventana.lienzo_modelo.ajuste and not ventana.panel_analisis.lienzo.ajuste
    ventana.controles.casilla.setChecked(True)
    assert ventana.acciones["grilla"].isChecked() and ventana.lienzo_modelo.ajuste


def test_titulo_con_asterisco_y_guardar(ventana, tmp_path):
    d = ventana.documento
    d.editar("Agregar carga", lambda p: p.agregar_carga_puntual(3.0, 10.0))
    assert ventana.windowTitle() == "ZeroSlope - Sin título*"
    ruta = str(tmp_path / "t.talud")
    ventana._pedir_guardar = lambda *a, **k: ruta
    assert ventana.guardar() is True
    assert ventana.windowTitle() == "ZeroSlope - t.talud"


def test_guardar_agrega_extension(ventana, tmp_path):
    ventana._pedir_guardar = lambda *a, **k: str(tmp_path / "sin_ext")
    ventana.guardar_como()
    assert ventana.documento.ruta.endswith("sin_ext.talud")


def test_deshacer_habilita_y_deshabilita(ventana):
    assert not ventana.accion_deshacer.isEnabled()
    ventana.documento.editar("Agregar carga", lambda p: p.agregar_carga_puntual(3.0, 10.0))
    assert ventana.accion_deshacer.isEnabled()
    assert "Agregar carga" in ventana.accion_deshacer.text()
    ventana.accion_deshacer.trigger()
    assert not ventana.accion_deshacer.isEnabled()
    assert ventana.accion_rehacer.isEnabled()
    assert ventana.windowTitle().endswith("*")           # deshacer deja el documento marcado como modificado


def test_nuevo_pregunta_si_hay_cambios(ventana):
    ventana.documento.editar("A", lambda p: p.agregar_carga_puntual(3.0, 10.0))
    preguntas = []
    ventana._preguntar = lambda *a, **k: preguntas.append(a) or False
    ventana.nuevo()
    assert len(preguntas) == 1 and ventana.documento.proyecto.cargas_puntuales
    assert ventana.aperturas_datos == []                 # Nuevo cancelado: no abre Datos del proyecto
    ventana._preguntar = lambda *a, **k: True
    ventana.nuevo()
    assert ventana.documento.proyecto.cargas_puntuales == []
    assert ventana.aperturas_datos == [1]                # Nuevo abre Datos del proyecto después de crear el proyecto


def test_abrir_archivo_corrupto_no_rompe(ventana, tmp_path, monkeypatch):
    mal = tmp_path / "mal.talud"
    mal.write_text("esto no es json", encoding="utf-8")
    ventana._pedir_abrir = lambda *a, **k: str(mal)
    errores = []
    from taludes.gui import app as modulo
    monkeypatch.setattr(modulo.mensajes, "showerror", lambda *a, **k: errores.append(a))
    ventana.abrir()
    assert len(errores) == 1


# ------------------------------------------------------------------ diálogo Datos del proyecto
def test_datos_del_proyecto_en_el_menu(ventana):
    textos = _textos(_menu(ventana, "Archivo"))
    assert "Datos del proyecto..." in textos
    ventana.accion_datos.trigger()
    assert ventana.aperturas_datos == [1]
    assert ventana.accion_datos.shortcut().toString() == "Ctrl+D"


def test_dialogo_proyecto_grupos_y_unidades(ventana):
    from PySide6.QtWidgets import QGroupBox, QLabel
    d = ventana.dialogo_proyecto
    assert d.windowTitle() == "Datos del proyecto"
    assert [g.title() for g in d.findChildren(QGroupBox)] == ["Datos del proyecto", "Norma y condición", "Unidades"]
    grupo = d.findChildren(QGroupBox)[2]
    assert [e.text() for e in grupo.findChildren(QLabel)] == ["Sistema: tonf, m. Se cambia en Ver > Unidades o con el botón de la barra de estado."]
    d.boton_aceptar.click()
    assert not d.isVisible()


def test_dialogo_muestra_norma_de_otro_pais(ventana):
    d = ventana.dialogo_proyecto
    ventana.documento.editar("Cambiar norma", lambda p: p.poner_norma("NSR-10"))
    assert ventana.documento.proyecto.pais == "Ecuador"                 # el país no cambia
    assert d.combo_norma.currentData() == "NSR-10"
    assert "otro país" in d.combo_norma.currentText()
    ventana.documento.deshacer()
    assert d.combo_norma.currentData() == "NEC"
    assert d.combo_norma.count() == 2


# ------------------------------------------------------------------ Datos del proyecto (cont.)
def test_proyecto_escribir_en_campo(ventana):
    t = ventana.dialogo_proyecto
    t.campos["cliente"].setText("Empresa X")
    t.campos["cliente"].textEdited.emit("Empresa X")
    assert ventana.documento.proyecto.datos["cliente"] == "Empresa X"
    assert ventana.windowTitle().endswith("*")


def test_proyecto_edicion_de_texto_fusiona(ventana):
    t = ventana.dialogo_proyecto
    for texto in ("A", "Ab", "Abc"):
        t.campos["ubicacion"].textEdited.emit(texto)
    assert ventana.documento.proyecto.datos["ubicacion"] == "Abc"
    ventana.documento.deshacer()
    assert ventana.documento.proyecto.datos["ubicacion"] == ""
    assert not ventana.documento.puede_deshacer


def test_proyecto_cambiar_pais_ajusta_normas(ventana):
    t = ventana.dialogo_proyecto
    p = ventana.documento.proyecto
    assert p.norma == "NEC"
    assert [t.combo_norma.itemText(i) for i in range(t.combo_norma.count())] == ["NEC", "Personalizada"]
    t.combo_pais.setCurrentText("Colombia")
    t.combo_pais.activated.emit(t.combo_pais.currentIndex())
    assert p.pais == "Colombia" and p.norma == "NSR-10"
    assert [t.combo_norma.itemText(i) for i in range(t.combo_norma.count())] == ["NSR-10", "Personalizada"]
    t.combo_pais.setCurrentText("Perú")
    t.combo_pais.activated.emit(t.combo_pais.currentIndex())
    assert p.norma == "CE.020"
    t.combo_pais.setCurrentText("Otro")
    t.combo_pais.activated.emit(t.combo_pais.currentIndex())
    assert p.norma == "Personalizada"


def test_proyecto_condicion_y_deshacer_refresca(ventana):
    t = ventana.dialogo_proyecto
    t.combo_condicion.setCurrentText("Temporal")
    t.combo_condicion.activated.emit(t.combo_condicion.currentIndex())
    assert ventana.documento.proyecto.condicion == "temporal"
    ventana.documento.deshacer()
    assert t.combo_condicion.currentText() == "Permanente"


# ------------------------------------------------------------------ modo Modelo (tabla de coordenadas)
def _celda_editar(tabla, fila, col, texto):
    tabla.item(fila, col).setText(texto)       # dispara itemChanged como una edición del usuario


def test_geometria_tabla_muestra_superficie_y_contacto(ventana):
    t = ventana.panel_modelo
    assert t.tabla_puntos.rowCount() == 4
    assert t.tabla_puntos.item(1, 1).text() == "12" and t.tabla_puntos.item(1, 2).text() == "10"
    t.combo_linea.setCurrentIndex(t.combo_linea.findText("Contacto 1"))
    t.combo_linea.activated.emit(t.combo_linea.currentIndex())
    assert t.tabla_puntos.rowCount() == 2
    # los x de los extremos del contacto aparecen bloqueados
    assert not (t.tabla_puntos.item(0, 1).flags() & Qt.ItemFlag.ItemIsEditable)
    assert t.tabla_puntos.item(0, 2).flags() & Qt.ItemFlag.ItemIsEditable
    nombres = [t.combo_linea.itemText(i) for i in range(t.combo_linea.count())]
    assert nombres == ["Superficie", "Contacto 1", "Nivel freático"]


def test_geometria_editar_celda_cambia_el_proyecto(ventana):
    t = ventana.panel_modelo
    _celda_editar(t.tabla_puntos, 1, 1, "13,5")
    assert ventana.documento.proyecto.superficie[1] == [13.5, 10.0]
    _celda_editar(t.tabla_puntos, 1, 2, "11")
    assert ventana.documento.proyecto.superficie[1] == [13.5, 11.0]
    assert t.tabla_puntos.item(1, 1).text() == "13.5"


def test_geometria_celda_invalida_vuelve_al_valor(ventana):
    t = ventana.panel_modelo
    _celda_editar(t.tabla_puntos, 1, 1, "abc")
    assert ventana.documento.proyecto.superficie[1] == [12.0, 10.0]
    assert t.tabla_puntos.item(1, 1).text() == "12"
    assert "no es un número" in ventana.statusBar().currentMessage()


def test_geometria_x_fuera_de_vecinos_se_recorta(ventana):
    t = ventana.panel_modelo
    _celda_editar(t.tabla_puntos, 1, 1, "50")
    assert ventana.documento.proyecto.superficie[1][0] == pytest.approx(26.99)
    assert t.tabla_puntos.item(1, 1).text() == "26.99"


def test_geometria_mover_por_api_actualiza_la_tabla(ventana):
    t = ventana.panel_modelo
    ventana.documento.editar("Mover punto", lambda p: p.mover_punto(SUP, 1, 8.0, 9.0))
    assert t.tabla_puntos.item(1, 1).text() == "8" and t.tabla_puntos.item(1, 2).text() == "9"
    ventana.documento.deshacer()
    assert t.tabla_puntos.item(1, 1).text() == "12"


def test_geometria_botones_de_puntos(ventana):
    t = ventana.panel_modelo
    sup = ventana.documento.proyecto.superficie
    t.tabla_puntos.selectRow(0)
    t.agregar_punto()                                 # entre el punto 1 y el 2: x = 6
    assert sup[1] == [6.0, 10.0]
    assert t.tabla_puntos.rowCount() == 5 and t._fila_actual() == 1
    t.insertar_antes()                                # antes de la fila 2 (índice 1): entre 0 y 6
    assert sup[1] == [3.0, 10.0] and len(sup) == 6
    t.borrar_punto()
    assert len(sup) == 5
    t.tabla_puntos.selectRow(0)
    t.borrar_punto()                                  # extremo: rechazado
    assert "extremos" in ventana.statusBar().currentMessage()


def test_geometria_borrar_linea(ventana):
    t = ventana.panel_modelo
    t.combo_linea.setCurrentIndex(t.combo_linea.findText("Nivel freático"))
    t.combo_linea.activated.emit(t.combo_linea.currentIndex())
    t.borrar_linea()
    assert ventana.documento.proyecto.nivel_freatico is None
    assert t.combo_linea.itemText(t.combo_linea.count() - 1) == "Nivel freático (ninguno)"
    t.combo_linea.setCurrentIndex(1)
    t.combo_linea.activated.emit(1)
    t.borrar_linea()
    assert ventana.documento.proyecto.contactos == [] and ventana.documento.proyecto.asignacion == [0]
    t.borrar_linea()                                  # la superficie no se borra
    assert "superficie" in ventana.statusBar().currentMessage().lower()


def test_definir_modelo_y_cargas(ventana):
    m, c = ventana.dialogo_modelo, ventana.dialogo_cargas
    p = ventana.documento.proyecto
    m.campo_y_fondo.setText("-15")
    m.campo_y_fondo.editingFinished.emit()
    assert p.y_fondo == -15.0
    m.campo_y_fondo.setText("5")                      # sobre el terreno: rechazado y se dice en la ventana
    m.campo_y_fondo.editingFinished.emit()
    assert p.y_fondo == -15.0 and m.campo_y_fondo.text() == "-15"
    assert not m.etiqueta_mensaje.isHidden() and m.etiqueta_mensaje.text()
    m.campo_gamma_w.setText("1.02")
    m.campo_gamma_w.editingFinished.emit()
    assert p.gamma_w == 1.02
    c.agregar_carga("puntual")
    c.agregar_carga("distribuida")
    assert len(p.cargas_puntuales) == 1 and len(p.cargas_distribuidas) == 1 and p.problemas() == []
    _celda_editar(c.tabla_puntuales, 0, 1, "25")
    assert p.cargas_puntuales[0]["P"] == 25.0
    _celda_editar(c.tabla_distribuidas, 0, 2, "-3")   # q negativa: rechazada
    assert p.cargas_distribuidas[0]["q"] == 5.0 and c.tabla_distribuidas.item(0, 2).text() == "5"
    c.tabla_puntuales.selectRow(0)
    c.borrar_carga("puntual")
    assert p.cargas_puntuales == []


def test_geometria_lienzo_sincroniza_la_tabla(ventana):
    from taludes.gui.qtk import Evento
    t = ventana.panel_modelo
    lz = t.lienzo
    lz.vista.escala, lz.vista.x0, lz.vista.y0 = 10.0, -5.0, -12.0
    lz.vista.redimensionar(lz.width(), lz.height())
    a, b = lz.vista.a_pantalla(27.0, 0.0)
    lz._disparar("<Button-1>", Evento(a, b))
    lz._disparar("<ButtonRelease-1>", Evento())
    assert t._fila_actual() == 2 and t.ref_actual == ("superficie",)
    a, b = lz.vista.a_pantalla(45.0, -2.0)
    lz._disparar("<Button-1>", Evento(a, b))
    assert t.ref_actual == ("contacto", 0) and t._fila_actual() == 1
    # y a la inversa: elegir una fila resalta el vértice en el lienzo
    t.combo_linea.setCurrentIndex(0)
    t.combo_linea.activated.emit(0)
    t.tabla_puntos.selectRow(3)
    assert (lz.sel_ref, lz.sel_punto) == (("superficie",), 3)


# ------------------------------------------------------------------ materiales y estratos
def _material(ventana, **campos):
    """Sustituye la ejecución de «Datos del material»: escribe los campos y pulsa Aceptar."""
    def abrir(d):
        for clave, texto in campos.items():
            (d.campo_nombre if clave == "nombre" else d.campos[clave]).setText(texto)
        d.boton_aceptar.click()
    ventana.dialogo_materiales._abrir_material = abrir


def test_estratos_cambiar_material_de_un_estrato(ventana):
    t = ventana.dialogo_estratos
    assert len(t.combos_estrato) == 2
    assert [t.combos_estrato[0].itemText(i) for i in range(2)] == ["Relleno", "Arcilla"]
    assert t.combos_estrato[0].currentText() == "Relleno" and t.combos_estrato[1].currentText() == "Arcilla"
    t.combos_estrato[0].setCurrentIndex(1)
    t.combos_estrato[0].activated.emit(1)
    assert ventana.documento.proyecto.asignacion == [1, 1]
    ventana.documento.deshacer()
    assert t.combos_estrato[0].currentText() == "Relleno"


def test_materiales_modificar_y_validar(ventana):
    t = ventana.dialogo_materiales
    p = ventana.documento.proyecto
    d = t.dialogo_material
    t.seleccionar(0)
    _material(ventana, c="1,5")
    t.botones["modificar"].click()
    assert p.materiales[0].c == 1.5 and t.tabla.item(0, 3).text() == "1.5"
    for campo, malo, parte in (("phi", "95", "phi"), ("gamma_nat", "0", "gamma_nat"), ("c", "-2", "c del"),
                               ("phi", "abc", "número"), ("nombre", "  ", "nombre")):
        d.preparar(0)
        (d.campo_nombre if campo == "nombre" else d.campos[campo]).setText(malo)
        d.show()
        d.boton_aceptar.click()
        assert d.isVisible(), campo                      # el error se ve en la ventana y no se cierra
        assert not d.etiqueta_mensaje.isHidden() and parte.lower() in d.etiqueta_mensaje.text().lower(), campo
        d.reject()
    m = p.materiales[0]
    assert (m.nombre, m.gamma_nat, m.c, m.phi) == ("Relleno", 1.8, 1.5, 25.0)
    t.seleccionar(1)
    _material(ventana, nombre="Arcilla blanda")
    t.modificar()
    assert p.materiales[1].nombre == "Arcilla blanda"
    assert ventana.dialogo_estratos.combos_estrato[1].currentText() == "Arcilla blanda"


def test_materiales_doble_clic_modifica(ventana):
    t = ventana.dialogo_materiales
    abiertos = []
    t._abrir_material = lambda d: abiertos.append((d.indice, d.campo_nombre.text()))
    t.seleccionar(1)
    t.tabla.cellDoubleClicked.emit(1, 0)
    assert abiertos == [(1, "Arcilla")]


def test_materiales_agregar_copiar_y_borrar(ventana):
    t = ventana.dialogo_materiales
    p = ventana.documento.proyecto
    _material(ventana)
    t.botones["agregar"].click()
    assert len(p.materiales) == 3 and t.tabla.rowCount() == 3 and p.materiales[2].nombre == "Material 3"
    t.seleccionar(0)
    t.botones["copiar"].click()
    assert len(p.materiales) == 4 and p.materiales[3].nombre == "Relleno (copia)"
    assert (p.materiales[3].phi, p.materiales[3].trama) == (p.materiales[0].phi, p.materiales[0].trama)
    t._abrir_material = lambda d: d.reject()            # cancelar «Datos del material»: no agrega nada
    t.botones["agregar"].click()
    assert len(p.materiales) == 4
    t.seleccionar(0)
    t.botones["borrar"].click()                          # en uso: se rechaza con mensaje
    assert len(p.materiales) == 4 and "estrato" in t.etiqueta_mensaje.text()
    t.seleccionar(3)
    t.botones["borrar"].click()
    assert len(p.materiales) == 3


def test_materiales_color(ventana):
    d = ventana.dialogo_materiales.dialogo_material
    d.preparar(0)
    d._elegir_color = lambda actual: "#112233"
    d.boton_color.click()
    assert d.boton_color.text() == "#112233"
    d.boton_aceptar.click()
    assert ventana.documento.proyecto.materiales[0].color == "#112233"
    d.preparar(0)
    d._elegir_color = lambda actual: None               # diálogo de color cancelado
    d.boton_color.click()
    d.boton_aceptar.click()
    assert ventana.documento.proyecto.materiales[0].color == "#112233"


def test_estratos_clic_en_estrato_selecciona_combo(ventana):
    from taludes.gui.qtk import Evento
    t = ventana.dialogo_estratos
    t.show()
    lz = t.lienzo
    lz.vista.escala, lz.vista.x0, lz.vista.y0 = 10.0, -5.0, -12.0
    lz.vista.redimensionar(lz.width(), lz.height())
    a, b = lz.vista.a_pantalla(40.0, -5.0)               # estrato 2 (índice 1)
    lz._disparar("<Button-1>", Evento(a, b))
    assert lz.estrato_sel == 1
    a, b = lz.vista.a_pantalla(5.0, 8.0)
    lz._disparar("<Button-1>", Evento(a, b))
    assert lz.estrato_sel == 0
    t.reject()


def test_estratos_siguen_los_contactos(ventana):
    t = ventana.dialogo_estratos
    ventana.documento.editar("Agregar contacto", lambda p: p.agregar_contacto([[0.0, 9.0], [45.0, 3.0]]))
    assert len(t.combos_estrato) == 3
    assert [c.currentText() for c in t.combos_estrato] == ["Relleno", "Relleno", "Arcilla"]
    ventana.documento.deshacer()
    assert len(t.combos_estrato) == 2


# ------------------------------------------------------------------ mensajes en español
def test_mensajes_con_botones_en_espanol(qapp, monkeypatch):
    from PySide6.QtWidgets import QMessageBox
    from taludes.gui.qtk import mensajes
    vistos = []
    monkeypatch.setattr(QMessageBox, "exec",
                        lambda self: vistos.append([b.text() for b in self.buttons()]) or 0)
    assert mensajes.askyesno("T", "¿Seguro?") is False
    assert mensajes.askokcancel("T", "¿Seguro?") is False
    mensajes.showinfo("T", "x")
    mensajes.showwarning("T", "x")
    mensajes.showerror("T", "x")
    assert vistos == [["Sí", "No"], ["Aceptar", "Cancelar"], ["Aceptar"], ["Aceptar"], ["Aceptar"]]
