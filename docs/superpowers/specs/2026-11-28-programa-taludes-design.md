# Diseño: programa de estabilidad de taludes (COTA CERO INGENIERÍA)

Fecha: 28/11/2026. Nombre comercial por definir (provisional: **ZeroSlope**, en la línea de ZeroBeam).
Base teórica y normativa: `docs/bases_de_calculo.md` (forma parte de este diseño).

## 1. Intención y por qué

Programa de escritorio para Windows que analiza la estabilidad de un talud desde cero, como GEO5 o Slide. El
usuario dibuja el talud con sus estratos, nivel freático y cargas, y el programa busca la superficie de falla circular
crítica y calcula el FS con Fellenius y Bishop simplificado, en condición estática y pseudo-estática. Al final verifica
el resultado contra la norma del país elegido y entrega una memoria de cálculo en PDF.

El autor lo usará en su trabajo profesional y después lo **venderá** a otros ingenieros latinoamericanos a un precio
bastante menor que GEO5 o Slide. Es el segundo producto de COTA CERO INGENIERÍA, después de ZeroBeam
(`..\Beam_Design_py`), y hereda su tecnología, su marca y su forma de trabajo.

## 2. Objetivos, no objetivos y antiobjetivos

**Objetivos de la primera versión**
- Resolver de punta a punta un caso como el del informe de la PUCE (`Marco_Teorico/Rev0_Grupo_C-Proyecto_Final.pdf`):
  - varios estratos;
  - nivel freático;
  - carga puntual y carga distribuida en la corona;
  - sismo pseudo-estático;
  - Fellenius y Bishop;
  - búsqueda del círculo crítico;
  - memoria en PDF.
- Normas: **Ecuador (NEC)**, **Colombia (NSR-10)**, **Perú (CE.020)** y un modo **Personalizado** (kh y FS mínimos a
  mano), para poder usarlo en cualquier país.
- Resultados confiables y demostrables: cada parte del cálculo se valida con casos publicados y se informa la
  diferencia en %.

**No objetivos (por ahora)**
- Superficies de falla no circulares (planares, en cuña, poligonales).
- Métodos rigurosos: Spencer, Morgenstern-Price, Janbu.
- Refuerzos: anclajes, geotextiles, pilotes, muros.
- Red de flujo, presión de poros por r_u, grieta de tracción, análisis probabilístico, 3D.
- Importar DXF (versión 2).
- Licencias, activación y firma digital (fase final y aplazable, como la fase 12 de ZeroBeam).

**Antiobjetivos (si pasa esto, el producto fracasa aunque funcione)**
- Un FS equivocado sin aviso. Si un cálculo no es fiable (por ejemplo, Bishop con m_α pequeño, o un círculo que no
  corta bien el terreno), el programa lo **dice**; nunca entrega el número sin más.
- Valores normativos sin verificar en el documento oficial.
- Aspecto de "hecho con IA": interfaz en azul marino, " · " como separador, textos genéricos.
- Que dibujar el talud sea más lento que en GEO5.

## 3. Restricciones

- Windows 10 y 11 de 64 bits, sin internet y sin tener que instalar Python.
- Todo en español: interfaz, memoria y mensajes.
- Unidades MKS, igual que ZeroBeam y que el informe de la PUCE:

  | Magnitud | Unidad |
  |---|---|
  | Longitud | m |
  | Fuerza | tonf (por metro de profundidad) |
  | Peso unitario | tonf/m³ |
  | Cohesión y presión | tonf/m² |
  | Ángulos | grados |
  | Momentos | tonf·m |

  γ_w = 1.0 tonf/m³.
- Marca COTA CERO, igual que en ZeroBeam:
  - Verde #08FE75 con negro; bordes finos en #05B957; títulos en negro.
  - Logo y la leyenda "© año COTA CERO INGENIERÍA. Todos los derechos reservados."
  - Separador " - ", nunca " · ". El "·" se usa solo como multiplicación en fórmulas.
  - Los recursos de marca están en `..\Beam_Design_py\beam_design\gui\recursos` y `gui/marca.py`.
- Las funciones nuevas van como **pestañas o subpestañas de una sola ventana**, nunca en ventanas nuevas.
- Se trabaja **por fases**: cada fase la revisa y la aprueba el autor antes de empezar la siguiente.

## 4. Enfoques considerados

| Enfoque | Ventajas | Costos | Decisión |
|---|---|---|---|
| **A. Escritorio PySide6, como ZeroBeam** | Reutiliza la capa `qtk` (lienzo con QPainter, tablas), el estilo, la marca, la memoria LaTeX con Tectonic, el instalador (PyInstaller + Inno Setup) y la autoprueba. Funciona sin internet | Vender un programa instalable exige licencias, protección del código y firma digital, y aun así se puede piratear | **Elegido por el autor** |
| B. Aplicación web (navegador + servidor Python) | El cobro por suscripción y las cuentas salen solos; sin instalador, licencias ni firma; funciona en Mac | Interfaz desde cero en JavaScript, servidor que se paga cada mes, no funciona sin internet, no aprovecha nada de ZeroBeam | Descartado por ahora |

Condición que mantiene abierta la puerta a B: el **motor de cálculo no depende de Qt**. Es Python puro, se prueba sin
interfaz y podría servir a una versión web sin reescribir los cálculos.

## 5. Decisiones del autor

1. Analizar el talud desde cero, como GEO5: geometría propia y búsqueda del círculo crítico.
2. El producto se vende. El atractivo es el precio frente a GEO5 y Slide.
3. Varias normas latinoamericanas: NEC primero; Colombia y Perú después.
4. La geometría **se dibuja con el mouse y se edita en una tabla de coordenadas**. Las dos cosas van en la primera
   versión.
5. Escritorio con PySide6, como ZeroBeam.
6. **Cargas de servicio.** Las cargas externas entran con su valor nominal, sin mayorar, porque el FS ya es el margen de
   seguridad (NSR-10 H.2.4.3 lo exige de forma expresa). Cada carga tiene un campo "factor de carga" que vale 1.0 por
   defecto. Si el usuario lo cambia (como el 1.4 del informe de la PUCE), la memoria lo dice de forma explícita.
7. **Sismicidad del sitio por listas (opción a).** El usuario elige la zona sísmica y el tipo de suelo; el programa toma
   Z o Aa y el factor de sitio de las tablas de la norma. La búsqueda por ciudad o municipio queda para la versión 2.
8. **Documentos de la NEC.** El autor autorizó descargar los textos oficiales de NEC-SE-GC y NEC-SE-DS desde fuentes
   oficiales (MIDUVI o Cámara de la Construcción) para verificarlos en la fase 4.

## 6. Arquitectura

```
taludes/                      (paquete; el nombre definitivo sigue al nombre comercial)
  motor/                      Python puro, sin Qt
    geometria.py              polilíneas, regiones de estrato, intersecciones círculo-terreno
    modelo.py                 Proyecto, Material, Estrato, NivelFreatico, CargaPuntual, CargaDistribuida,
                              Sismo, Circulo, Dovela (dataclasses serializables a JSON)
    dovelas.py                discretización de un círculo en dovelas (W, α, Δl, b, u, c', φ', centroide)
    metodos.py                fellenius(), bishop() sobre una lista de dovelas -> ResultadoFS
    busqueda.py               grilla de centros x radios -> círculo crítico por método
    normas/                   un módulo por norma (ver sección 8)
      base.py, nec.py, nsr10.py, ce020.py, personalizada.py
  gui/                        PySide6 (reutiliza qtk, estilo, marca de ZeroBeam, copiados y adaptados)
  memoria.py                  memoria LaTeX -> PDF con Tectonic
  version.py, rutas.py, autoprueba.py
tests/                        pytest; los casos de validación son pruebas automáticas
instalador/                   PyInstaller + Inno Setup, como ZeroBeam
docs/                         bases de cálculo, specs, validaciones en PDF
```

El código de ZeroBeam **se copia y se adapta**; no se importa como dependencia. Los dos productos evolucionan por
separado.

## 7. Motor de cálculo

### 7.1 Modelo de geometría

- **Superficie del terreno:** polilínea abierta de izquierda a derecha, con x estrictamente creciente.
- **Contactos entre estratos (interfaces, como en GEO5):** polilíneas de borde a borde del modelo, ordenadas de arriba
  hacia abajo.
  - Un contacto **puede coincidir con la superficie o con otro contacto** en un tramo. Si queda por encima del terreno,
    se recorta a la superficie.
  - Así se representan estratos que afloran en la cara del talud, cuñas y lentes. Ejemplo: el problema ACADS 1(c), con
    tres suelos, se describe con dos contactos que coinciden con el pie y entre sí hasta x = 40.
  - Cada franja entre dos contactos consecutivos es un estrato con un **material**: nombre, γ_nat, γ_sat, c', φ'. El
    último estrato llega hasta el fondo del modelo.
  - Los contactos no pueden cruzarse, pero sí tocarse.
  - Decisión del diseñador (30/11/2026), que reemplaza el modelo de "regiones generales" de la versión anterior: cubre
    los mismos casos con mucha menos complejidad y es lo que hace GEO5.
- **Nivel freático:** polilínea opcional. Por debajo de ella se usa γ_sat; por encima, γ_nat.
- **Validaciones:** las líneas no se cruzan, x crece y cada estrato tiene material. El programa avisa si algo falla.

### 7.2 Discretización (círculo -> dovelas)

1. Se calculan las intersecciones del círculo con la superficie del terreno: x_entrada y x_salida. Si no hay dos
   intersecciones válidas, o la masa deslizante sale del modelo, el círculo se descarta y se dice por qué.
2. Se divide [x_entrada, x_salida] en **n dovelas**: 30 por defecto, configurable. Además, los bordes de las dovelas
   se ajustan para que caigan en los vértices de la superficie y en los cruces del círculo con contactos o con el
   nivel freático, así ninguna dovela mezcla dos condiciones en la base.
3. Para cada dovela:
   - **Peso W:** área de cada estrato dentro de la dovela, con γ_sat o γ_nat según el nivel freático, sumada.
     Se recomienda recortar los polígonos de forma exacta; el método queda a criterio del constructor.
   - **Base:** b, α (positiva cuando la base sube hacia la cresta) y Δl = b/cos α.
   - **c', φ':** los del estrato donde cae el punto medio de la base.
   - **u:** γ_w · (y_NF − y_base) en el punto medio de la base, o 0 si la base queda sobre el nivel freático.
     Altura vertical, como en el informe de la PUCE.
   - **Centroide** de la dovela, que es el brazo de la fuerza sísmica.
4. **Cargas:** la carga distribuida q se suma como q·b al peso de cada dovela que cubre (solo la parte cubierta).
   La carga puntual P se suma a la dovela donde cae. Las dos entran en el numerador y en el denominador. El informe de
   la PUCE solo la puso en el denominador, como M_n/R; para φ' = 0 da lo mismo, y la memoria explica el criterio.
5. **Sismo:**
   - F_h = kh · W, aplicada en el centroide.
   - Su momento respecto al centro, F_h · d_i, se suma al momento actuante.
   - kv es opcional (0 por defecto): el peso efectivo pasa a ser W·(1 − kv).
   - Las cargas externas no reciben fuerza sísmica en la primera versión. La memoria lo dice.

### 7.3 Métodos

Las fórmulas están en `docs/bases_de_calculo.md`, secciones 3 a 6.

- **Fellenius:** explícito. Tiene dos variantes de presión de poros: (A) `u·Δl·cos²α`, la del informe de la PUCE,
  y (B) `u·Δl`, la clásica. **La variante B es la predeterminada** porque es más conservadora y es la de GEO5 y Slide
  (el constructor debe confirmarlo en sus manuales). La A queda como opción. La memoria dice cuál se usó.
- **Bishop simplificado:**
  - Iterativo. Arranca con FS₀ = FS de Fellenius, tolerancia 1e-4, máximo 100 iteraciones.
  - Si no converge, lo dice.
  - **Aviso** si alguna dovela tiene m_α < 0.2; el resultado se marca como poco fiable.
- El resultado incluye el FS, la tabla por dovela (todos los términos intermedios, para la memoria), Σ momentos
  resistentes y actuantes, el número de iteraciones y los avisos.

### 7.4 Búsqueda del círculo crítico

- **Modo círculo definido:** el usuario da el centro y el radio, o el centro y un punto por donde pasa. Sirve para
  reproducir casos publicados y para revisiones.
- **Modo búsqueda:**
  - Una **grilla rectangular de centros** de nx × ny puntos. El programa propone una sobre la cresta y el usuario
    puede moverla o redimensionarla en el dibujo.
  - Para cada centro, un **rango de radios**: radio mínimo, radio máximo y número de pasos. Se descartan los círculos
    que no son válidos.
  - Opción de **refinar** alrededor del mínimo con una grilla más fina.
- El círculo crítico se reporta **por separado para cada método**, porque el de Fellenius puede no ser el de Bishop.
  También se dibuja el mapa de FS de la grilla y los círculos con FS menor que el mínimo de la norma.
- Filtros contra resultados absurdos: profundidad mínima de la masa deslizante y peso mínimo, configurables. Evitan que
  el "crítico" sea un círculo superficial de unos centímetros.
- Rendimiento: una búsqueda de 20 × 20 centros × 20 radios con 30 dovelas debe tardar pocos segundos. Se puede
  vectorizar con numpy si hace falta. La interfaz muestra el avance y no se congela.

## 8. Normas

Cada norma es un módulo que implementa la misma interfaz:

- `datos_requeridos()`: los campos que pide la interfaz (zona, tipo de suelo, material para K_ST/a_max, etc.).
- `kh(datos)`: el coeficiente sísmico con su procedimiento paso a paso, para la memoria.
- `fs_minimos(condicion)`: los FS mínimos estático y pseudo-estático según la condición (permanente o temporal).
- `citas()`: artículos y tablas para la memoria.

| Norma | Estado de la verificación | Notas |
|---|---|---|
| NEC-SE-GC / NEC-SE-DS (Ecuador) | **Falta verificar** en el texto oficial. Por ahora, del informe de la PUCE: FS 1.50 / 1.05, kh = 0.6·Z·Fa | Z y Fa de las tablas de NEC-SE-DS (tipo de suelo A a F) |
| NSR-10 Título H (Colombia) | Verificada (tabla H.2.4-1, H.5.2.5, tabla H.5.2-1) | Diseño 1.50 / 1.05; construcción 1.25 / 1.00 con parámetros sísmicos al 50 %; K_ST/a_max mínimo según el material; a_max del Título A |
| CE.020 (Perú) | Verificada (art. 7.1.1) | FS 1.5 / 1.25. **Sin fórmula de kh**: lo ingresa el usuario (con una ayuda opcional desde Z de la E.030) y la memoria lo deja como criterio del profesional |
| Personalizada | — | kh y FS mínimos a mano |

Regla: **ningún valor normativo entra al código sin estar verificado en el documento oficial**. La cita se guarda junto
al valor.

El proyecto guarda la condición del talud (**permanente o temporal/construcción**), porque Colombia la distingue.

## 9. Interfaz

Una sola ventana con pestañas. Esta es la propuesta inicial, y el autor la revisa en cada fase:

1. **Proyecto:** datos del proyecto para la memoria, país y norma, condición permanente o temporal, unidades
   (solo informativo).
2. **Geometría:** lienzo de dibujo y tabla de coordenadas.
   - Herramientas: superficie, contacto de estrato, nivel freático, carga puntual, carga distribuida, seleccionar y
     mover.
   - Ajuste a la grilla (paso configurable), coordenadas del cursor, zoom y desplazamiento, deshacer y rehacer.
   - Al seleccionar una línea, la tabla muestra sus puntos. La tabla y el dibujo se sincronizan en los dos sentidos
     (agregar, borrar e insertar puntos desde la tabla).
3. **Materiales:** tabla de materiales y asignación por clic sobre la región del estrato.
4. **Sismo:** los datos que pide la norma elegida y el kh resultante con su procedimiento.
5. **Análisis:** círculo definido o búsqueda (grilla y radios editables también en el dibujo), métodos, n dovelas,
   variante de Fellenius y botón Calcular.
6. **Resultados:**
   - El dibujo con el círculo crítico y las dovelas, y la tabla por dovela.
   - El FS de cada método en condición estática y pseudo-estática, frente al mínimo de la norma, con
     cumple / no cumple en los colores de ZeroBeam.
   - Avisos y el mapa de FS de la búsqueda.
7. **Memoria:** genera el PDF.

Proyecto: **Nuevo / Abrir / Guardar** en un archivo JSON con extensión propia. Al abrir el programa se carga un ejemplo,
como en ZeroBeam.

## 10. Entregables del programa

- **Memoria de cálculo PDF** (LaTeX + Tectonic, mismo formato que ZeroBeam): portada, datos, geometría, materiales,
  procedimiento de kh según la norma, círculo crítico, tabla de dovelas, FS de cada método, verificación normativa,
  avisos y referencias.
- **Figuras** del talud y del círculo crítico exportables en PNG.

## 11. Validación

Es tan importante como el código, porque es lo que se vende.

1. **Ejemplo Maple Flow** (5 dovelas dadas): Bishop 1.776.
2. **Informe PUCE**, fallas A, B y C, estáticas y pseudo-estáticas, con las tablas de dovelas del informe. Se prueba
   el motor con "dovelas dadas", sin geometría. Resultados manuales y de GEO5 en `docs/bases_de_calculo.md`, sección 8.
3. **Problemas de referencia ACADS** (Giam y Donald, 1989), los que usan los manuales de verificación de Slide y
   SLOPE/W: talud homogéneo, estratificado, con nivel freático y con sismo. Se comparan con los valores publicados.
   Es la validación con geometría completa y búsqueda, y la más convincente para vender.
4. **PDFs de validación** con diferencias en %, en el menú Ayuda y en la página pública, como en ZeroBeam.

**Origen de los datos ACADS (decisión del diseñador):** se toman de los manuales de verificación públicos de Slide
(Rocscience) y SLOPE/W (GeoSlope). Solo se usan problemas con superficie circular, sin grieta de tracción y sin
refuerzo.

**Criterios para aprobar (decisión del diseñador):**

| Comparación | Tolerancia |
|---|---|
| Ejemplo Maple y tablas de la PUCE (mismas dovelas) | ≤ 0.5 % (solo redondeo) |
| ACADS y otros programas (otra discretización y otra búsqueda) | ≤ 3 %, explicando cada diferencia |

La diferencia del 17 % entre el cálculo manual de la falla B de la PUCE y GEO5 no se usa como criterio: viene de la
discretización a mano del informe.

## 12. Fases

Cada una se revisa y se aprueba antes de empezar la siguiente.

| Fase | Contenido | Se aprueba con |
|---|---|---|
| 1 | Motor con dovelas dadas: Fellenius (dos variantes), Bishop, sismo. En el modo "dovelas dadas" se acepta además un momento externo M_n (término M_n/R solo en el denominador) para reproducir el informe de la PUCE; en el modo con geometría, las cargas van al peso de la dovela (7.2) | Pruebas Maple y PUCE en verde |
| 2 | Geometría y discretización: estratos, nivel freático, cargas, círculo definido | Pruebas contra soluciones analíticas (áreas y FS con φ = 0) + dibujos de prueba en matplotlib + barrido grueso de círculos en los problemas ACADS 1(a), 1(c), 1(d) y Yamagami-Ueta, comparado con Slide2 (≤ 3 %). Los manuales publicados no dan el centro del círculo crítico, así que no hay "círculo dado" con el que comparar |
| 3 | Búsqueda del círculo crítico | Casos ACADS con búsqueda |
| 4 | Normas: NEC (descargar y verificar primero), NSR-10, CE.020, Personalizada. Zona y suelo por listas desde las tablas de cada norma | Revisión de citas contra los PDF oficiales |
| 5 | Interfaz: ventana, Proyecto, Geometría (dibujo + tabla), Materiales | Revisión del autor con capturas |
| 6 | Interfaz: Sismo, Análisis, Resultados | Revisión del autor |
| 7 | Memoria PDF | PDF de ejemplo |
| 8 | PDFs de validación + autoprueba | PDFs |
| 9 | Instalador | Prueba en otra PC |
| 10 | Licencias, activación, protección, firma | Aplazable; depende de decisiones de negocio |

## 13. Decisiones del diseñador (el autor puede cambiarlas)

- Unidades MKS (tonf, m). Hay un convertidor desde kN solo para comparar con casos en SI.
- 30 dovelas por defecto, con bordes ajustados a vértices y contactos.
- Fellenius predeterminado: variante clásica `u·Δl` (más conservadora). La del informe de la PUCE queda como opción.
- Las cargas externas se suman al peso de la dovela (entran en el numerador y en el denominador) y no reciben fuerza
  sísmica.
- Contactos entre estratos que pueden terminar en la superficie: modelo de regiones generales.
- Datos ACADS tomados de los manuales públicos de Slide y SLOPE/W. Tolerancias: ≤ 0.5 % con las mismas dovelas y
  ≤ 3 % frente a otros programas.
- El modo "dovelas dadas" acepta el momento externo M_n/R para reproducir el informe de la PUCE.
- kv = 0 por defecto.
- Bishop arranca con FS de Fellenius, tolerancia 1e-4, aviso si m_α < 0.2.
- El círculo crítico se reporta por método.
- El código de ZeroBeam se copia y se adapta; no se comparte como paquete.
- Nombre provisional "ZeroSlope", sin decidir.

## 14. A criterio del constructor

- Algoritmo de recorte de polígonos y librería (por ejemplo, shapely o implementación propia), siempre que el área sea
  exacta.
- Vectorización de la búsqueda y uso de hilos para no congelar la interfaz.
- Estructura interna de las clases de la interfaz y cuánto de `qtk` se reutiliza tal cual.
- Formato exacto del JSON del proyecto (con número de versión del formato).
