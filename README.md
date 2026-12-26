<p align="center">
  <img src="docs/img/zeroslope-96.png" width="80" height="80" alt="">
</p>

<h1 align="center">ZeroSlope</h1>

<p align="center">
  Estabilidad de taludes por equilibrio límite.<br>
  Cinco métodos, búsqueda del círculo crítico, sismo pseudo-estático, verificación normativa y memoria de cálculo en PDF.
</p>

<p align="center">
  <a href="https://github.com/racalleo/ZeroSlope/releases/latest"><img alt="Última versión" src="https://img.shields.io/github/v/release/racalleo/ZeroSlope?label=versi%C3%B3n&color=05b957"></a>
  <img alt="Windows 10 y 11, 64 bits" src="https://img.shields.io/badge/Windows-10%20%7C%2011%20(64%20bits)-0b0b0b">
  <a href="LICENSE"><img alt="Licencia MIT" src="https://img.shields.io/badge/licencia-MIT-0b0b0b"></a>
</p>

---

ZeroSlope analiza la estabilidad de un talud desde cero: se dibuja la geometría, se definen los estratos, el nivel
freático, las cargas y el sismo, y el programa busca el círculo crítico, verifica el factor de seguridad contra la
norma y entrega la memoria de cálculo. Es gratuito, de código abierto, no requiere internet y se desarrolla en
[COTA CERO INGENIERÍA](https://www.instagram.com/cotacero.ingenieria/).

![Modo Modelo con el talud de ejemplo](capturas/modelo.png)

## Descarga

Descargue el instalador desde la [página de la última versión](https://github.com/racalleo/ZeroSlope/releases/latest)
o desde [cotacero.xyz](https://cotacero.xyz/software).

| Archivo | Contenido |
|---|---|
| `Setup_ZeroSlope_1.0.0.exe` | Programa completo con manual, documentos de validación y motor de memoria PDF incluidos. |

## Qué hace

**Geometría con el mouse o con tabla.** La superficie, los contactos entre estratos y el nivel freático se dibujan
sobre el lienzo y se editan en una tabla de coordenadas, sincronizadas en los dos sentidos. Deshacer y rehacer (100 pasos)
dentro de la sesión.

**Cinco métodos de equilibrio límite.** Fellenius, Bishop simplificado, Janbu corregido, Spencer y
Morgenstern-Price. Se eligen los que se quieran calcular y el crítico se reporta por separado para cada uno.

**Búsqueda del círculo crítico.** Grilla de centros con niveles de tangencia, refinamiento automático y mapa de
factores de seguridad. También se puede definir un círculo a mano.

**Sismo y normas.** Análisis estático y pseudo-estático con el coeficiente sísmico de la norma elegida:
NEC (Ecuador), NSR-10 (Colombia), CE.020 (Perú) o personalizada. Cada valor normativo guarda su cita.

**Cargas y agua.** Cargas puntuales y distribuidas, nivel freático con presión de poros y tramas por tipo de
material.

**Memoria de cálculo en PDF.** Con el logo, los datos y el pie de su empresa, textos propios, adjuntos, papel Carta
o A4, y las fórmulas, tablas de dovelas y figuras de los métodos calculados. Se genera sin internet.

**Unidades y tema.** tonf, kN o kgf, y tema claro u oscuro.

| Análisis | Resultados |
|---|---|
| ![Modo Análisis](capturas/analisis.png) | ![Modo Resultados con el círculo crítico](capturas/resultados.png) |
| **Mapa de factores de seguridad** | |
| ![Mapa de FS](capturas/mapa.png) | |

## Requisitos

- Windows 10 u 11 de 64 bits.
- No necesita internet ni instalar nada más: incluye Qt y el motor LaTeX (Tectonic).

## Instalación

1. Ejecute `Setup_ZeroSlope_1.0.0.exe` y siga el asistente.
2. Abra ZeroSlope desde el menú Inicio. El manual de inicio rápido está en el menú **Ayuda**.

**Aviso de Windows.** El instalador todavía no tiene firma digital, por lo que Windows SmartScreen muestra «Windows
protegió su PC». Haga clic en **Más información** y luego en **Ejecutar de todas formas**. Por el mismo motivo,
algunos antivirus analizan el archivo con más cuidado la primera vez.

**Verificar la descarga.** Cada versión publica la huella SHA-256 del instalador. Para comprobarla, abra PowerShell
en la carpeta de descargas y compare el resultado con el de la página de la versión:

```powershell
Get-FileHash .\Setup_ZeroSlope_1.0.0.exe -Algorithm SHA256
```

## Validación

Cada parte del cálculo se comparó con casos publicados y con Slide2. Los documentos también están en el menú
**Ayuda** del programa.

| Documento | Resultado |
|---|---|
| [Validación del programa](taludes/ayuda/Validacion_ZeroSlope.pdf) | Todos los casos con su diferencia porcentual |
| Fellenius y Bishop con dovelas dadas (Maple y PUCE) | Diferencia máxima 0.28 % |
| Geometría y dovelas, ACADS y Yamagami-Ueta frente a Slide2 | Diferencia máxima 0.46 % |
| Búsqueda del círculo crítico frente a Slide2 | Diferencia máxima 0.70 % |
| Janbu, Spencer y Morgenstern-Price, ACADS 1(a), 1(c) y 1(d) frente a Slide2 | Diferencia máxima 0.70 % |
| [Revisión normativa](taludes/ayuda/Revision_normativa_ZeroSlope.pdf) | Fórmulas y valores de NEC, NSR-10 y CE.020 con su cita |

El detalle de cada comparación está en [docs/validacion](docs/validacion) y las fórmulas con sus fuentes en
[docs/bases_de_calculo.md](docs/bases_de_calculo.md). Ejemplo de resultado:
[memoria de cálculo](taludes/ayuda/Memoria_ejemplo.pdf).

## Alcance

ZeroSlope analiza taludes en dos dimensiones, por metro de profundidad, con material de Mohr-Coulomb (c y φ) y
superficies de falla circulares. Unidades MKS internas (m, tonf, tonf/m³).

No incluye, por ahora:

- superficies de falla no circulares;
- grietas de tracción;
- elementos de refuerzo (anclajes, geosintéticos, pilotes);
- análisis de infiltración ni de deformaciones.

Los resultados son una herramienta de apoyo. El ingeniero responsable debe revisarlos y es quien responde por el
diseño.

## Desde el código

Requiere Python 3.12 o superior.

```powershell
pip install PySide6 Pillow
python main.py
python main.py --autoprueba <carpeta>
```

Para generar la memoria en PDF hace falta [Tectonic](https://tectonic-typesetting.github.io/) (el instalador ya lo
incluye). Pruebas: `pip install pytest pymupdf matplotlib` y `python -m pytest -q`. El motor de cálculo
(`taludes/motor/`) es Python puro, sin Qt ni numpy.

## Su opinión

Para reportar un error, abra un [issue](https://github.com/racalleo/ZeroSlope/issues/new) con los pasos para
reproducirlo. Si el programa no abre, adjunte el archivo `%LOCALAPPDATA%\ZeroSlope\error.txt`.

## Licencia

ZeroSlope es software libre bajo la licencia MIT, también para trabajo profesional. El texto completo está en
[LICENSE](LICENSE) y la lista de componentes de terceros que incluye, en la carpeta `licencias` de la instalación.

© 2026 COTA CERO INGENIERÍA.
