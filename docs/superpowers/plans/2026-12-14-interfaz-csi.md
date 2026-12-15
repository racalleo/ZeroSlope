# Interfaz de una sola área de trabajo, al estilo CSI

Rama nueva **`interfaz-csi` desde `fase9-pulido`** (que sigue sin unir). Un solo subagente Sonnet la ejecuta con TDD y
un commit por tarea (en español, con la línea `Co-Authored-By`). Sin merge ni push.

Pedido del autor: Materiales y Sismo dejan de ser pestañas y pasan a ventanas emergentes en un menú **Definir** (como en
ETABS/SAP2000); se quita el menú Editar; fuera las pestañas: iconos y ventanas emergentes; aspecto más profesional.
Esto **anula la regla de CLAUDE.md** "pestañas o subpestañas, nunca ventanas nuevas": actualizarla en T8.

Reglas fijas: español; marca COTA CERO (verde #08FE75 solo en la herramienta activa, Calcular y la selección); nunca
" · "; nada con aspecto de IA; temas claro y oscuro; unidades tonf/kN/kgf; motor, `calculo.py`, `memoria.py`, `perfil.py`
y formato `.talud` **sin cambios**; nunca `QT_QPA_PLATFORM=offscreen`; las pruebas no tocan el perfil ni la
configuración reales. **Ninguna función actual puede desaparecer**: antes de empezar, listar todas las acciones de la
interfaz actual y, al final, comprobar en el reporte dónde quedó cada una.

## Diseño

```
Archivo  Definir  Dibujar  Analizar  Resultados  Memoria  Ver  Ayuda
[Nuevo Abrir Guardar | Deshacer Rehacer | Materiales Sismo Opciones CALCULAR | Resultados Dovelas Memoria | Zoom+ Zoom- Ajustar]
+-----------+----------------------------------------------+---------------------+
| dibujo    |                                              | Explorador (árbol)  |
| (vertical)|            lienzo                            |---------------------|
|           |                                              | Panel contextual    |
+-----------+----------------------------------------------+---------------------+
 ayuda de la herramienta               x, y | Ajuste 0.5 m | tonf, m | © COTA CERO
```

### Menús
| Menú | Acciones |
|---|---|
| Archivo | Nuevo, Abrir, Datos del proyecto (Ctrl+D), Guardar, Guardar como, Salir |
| Definir | Materiales... (Ctrl+M), Estratos (asignación)..., Norma y sismo..., Cargas..., Modelo (y_fondo, γw)... |
| Dibujar | Seleccionar (Esc), Superficie, Contacto, Nivel freático, Carga puntual, Carga distribuida, Borrar (Supr), Ajustar a grilla |
| Analizar | Opciones de análisis, Proponer grilla, Calcular (F5), Cancelar cálculo |
| Resultados | Mostrar modelo, Círculo crítico, Mapa de FS, Resumen, Tabla de dovelas..., Guardar imagen... |
| Memoria | Generar memoria..., Perfil de empresa... |
| Ver | Acercar, Alejar, Ajustar vista, Tema, Unidades, Explorador (mostrar/ocultar) |
| Ayuda | igual que hoy |

**Sin menú Editar:** Deshacer y Rehacer quedan como iconos de la barra y atajos Ctrl+Z y Ctrl+Y (las `QAction` se
agregan a la ventana con `addAction` para que el atajo funcione sin menú).

### Área de trabajo: una sola, con tres modos
Un `QStackedWidget` central (lienzo) y otro a la derecha (panel contextual), sincronizados. `App.poner_modo(m)` con
`m` en `"modelo"`, `"analisis"`, `"resultados"`; reutilizar los lienzos y paneles actuales, reubicados.
- **modelo** (al abrir): `EditorTalud`; la barra de herramientas de dibujo pasa a la **barra vertical izquierda** de la
  ventana (se desactiva en los otros modos). Panel derecho: línea activa y su tabla de coordenadas.
- **analisis**: `LienzoAnalisis`; panel derecho con las opciones actuales de Análisis (grilla, tangencias, círculo,
  opciones), Calcular, Cancelar y avance. **No es ventana modal**, porque la grilla se arrastra en el dibujo. "Opciones
  de análisis" activa este modo.
- **resultados**: círculo crítico o mapa de FS; panel derecho con las tarjetas del Resumen, los selectores de
  condición y método y los avisos. Deshabilitado sin resultado; se avisa si está desactualizado. Al terminar un cálculo
  se entra aquí. La tabla de dovelas se abre en una ventana **no modal** y redimensionable.

Un conmutador de modo visible (tres botones: Modelo, Análisis, Resultados) en el extremo de la barra de iconos: el
usuario siempre sabe dónde está. F5 calcula desde cualquier modo.

### Explorador del modelo (`gui/explorador.py`)
`QTreeWidget`: Geometría (Superficie, Contactos, Nivel freático), Estratos (uno por fila, con su material y muestra de
color), Materiales, Cargas, Norma y sismo, Análisis, Resultados. Un clic selecciona en el lienzo y el panel; doble clic
abre la ventana de definición o el modo que corresponda. Se refresca con el `Documento`.

### Ventanas de definición (`gui/dialogos/`)
Todas heredan de una base `DialogoDefinir`: título, márgenes iguales, **Aceptar** y **Cancelar** abajo a la derecha,
Esc cancela, tamaño recordado durante la sesión.
- **Transacción:** `Documento.iniciar_grupo(descripcion)`, `aceptar_grupo()`, `cancelar_grupo()` (sin Qt, con
  pruebas). Dentro del grupo las ediciones siguen en vivo (el dibujo se actualiza); Aceptar deja **un solo** paso de
  deshacer (ninguno si no hubo cambios); Cancelar restaura proyecto, `resultado`, `modificado`, rehacer y ruta tal como
  estaban. Sin grupos anidados.
- **Materiales** (como ETABS): lista con muestra de color y trama; botones Agregar, Copiar, Modificar (doble clic),
  Borrar. Modificar/Agregar abre **Datos del material** (nombre, γ nat, γ sat, c', φ', color, trama, con vista de la
  trama); se valida al aceptar y un error se muestra en la ventana sin cerrarla.
- **Estratos:** asignación de material por estrato (de arriba hacia abajo) con el dibujo de estratos actual.
- **Norma y sismo:** el contenido de `PestanaSismo`.
- **Cargas** y **Modelo:** las tablas de cargas y los campos y_fondo y γw que hoy están en Geometría.
- **Memoria:** una ventana con las cuatro subpestañas actuales y **Generar memoria** (dentro de un diálogo las
  subpestañas sí van). No usa la transacción: sus cambios se aplican en vivo y el botón es **Cerrar**. "Perfil de
  empresa" abre la misma ventana en la subpestaña Empresa.
- **Datos del proyecto:** adoptar la base común (con Cancelar).

### Aspecto
- **Iconos propios** SVG de línea en `gui/recursos/iconos/` (24 x 24, trazo 1.6, un color tomado del tema y repintado al
  cambiar de tema), dibujados por nosotros (sin descargar librerías). `gui/iconos.py`: `icono(nombre, tema)`. Botones de
  30 px; herramienta activa con fondo verde e icono negro. Cada acción con tooltip "Nombre (atajo)".
- **Barra de estado:** izquierda la ayuda de la herramienta activa (hoy es una línea sobre el lienzo); derecha
  coordenadas del cursor en las unidades del proyecto, ajuste (casilla y paso), botón de unidades y derechos.
- **Lienzo:** sin borde de tarjeta, ocupa todo; rueda acerca hacia el cursor, botón central desplaza, doble clic
  central ajusta la vista (verificar lo que ya existe), clic derecho con menú contextual según lo que haya debajo, Esc
  cancela la herramienta.
- Densidad uniforme (márgenes 6 px, altura de control 26 px), grupos con título simple sin tarjetas redondeadas.
- Ventana mínima 1100 x 680; el panel derecho se puede redimensionar y ocultar (`QSplitter`; no `QDockWidget` flotantes).

## Tareas (un commit por tarea, suite completa en verde en cada una)
**T1.** Transacciones en `Documento` (`tests/test_documento_grupo.py`).
**T2.** `gui/iconos.py` y los SVG; hoja de contactos de todos los iconos en claro y oscuro, revisada con Read.
**T3.** Ventana principal: menús sin Editar, barra de iconos, barra vertical de dibujo, `poner_modo`, conmutador,
atajos; se quitan las pestañas. Adaptar las pruebas existentes (conservar lo que verifican, no borrarlas).
**T4.** Ventanas Materiales, Datos del material, Estratos, Norma y sismo, Cargas, Modelo y base común
(`tests/test_gui_definir.py`: Aceptar un paso de deshacer, Cancelar restaura, error de validación).
**T5.** Explorador y paneles derechos de los modos modelo y análisis.
**T6.** Modo resultados, ventana de dovelas, ventana de memoria.
**T7.** Barra de estado, coordenadas, menú contextual, navegación del lienzo.
**T8.** Capturas (`docs/fuentes/captura_interfaz.py` -> `docs/validacion/interfaz_*.png`: tres modos en claro, uno en
oscuro y cada ventana), actualizar `app_captura.py`, `manual.py` y sus capturas, regenerar la ayuda, autoprueba,
`CLAUDE.md` (regla de interfaz, mapa de archivos, comandos). Revisar con Read cada captura: nada cortado ni superpuesto
a 1100 x 680 y a 1400 x 850.

## Fuera de alcance
Pantalla de inicio con recientes, asistente de talud, biblioteca de materiales predefinidos, autoguardado, entrada de
coordenadas por línea de comandos, cinta tipo Office, paneles flotantes, animaciones, cambios en la memoria, Janbu y
Morgenstern-Price, instalador. Si el plan choca con el código, resolver con lo más simple y anotarlo como "ruling".

## Review Focus
Ninguna función perdida; Cancelar restaura todo; bloqueo durante el cálculo en menús, iconos, atajos, explorador y
ventanas; resultado desactualizado visible; iconos legibles en ambos temas; `git diff fase9-pulido -- taludes/motor
taludes/calculo.py taludes/memoria.py taludes/perfil.py` vacío.
