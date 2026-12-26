# ZeroSlope

Programa de escritorio para Windows que analiza la estabilidad de taludes por equilibrio límite.
Desarrollado por **COTA CERO INGENIERÍA**. Gratuito y de código abierto (licencia MIT).

- **Métodos:** Fellenius, Bishop simplificado, Janbu corregido, Spencer y Morgenstern-Price, con búsqueda del círculo crítico.
- **Datos:** geometría dibujada con el mouse o tabla de coordenadas, estratos, nivel freático, cargas y sismo pseudo-estático.
- **Normas:** NEC (Ecuador), NSR-10 (Colombia), CE.020 (Perú) y personalizada.
- **Salidas:** verificación normativa y memoria de cálculo en PDF con el logo y los datos de tu empresa.
- **Validación:** diferencia máxima de 0.70 % frente a Slide2 en los casos ACADS (ver `docs/validacion/`).

## Descarga

Instalador para Windows 10 y 11 (64 bits): [Releases](https://github.com/racalleo/ZeroSlope/releases) o
[cotacero.xyz](https://cotacero.xyz/software). El instalador no tiene firma digital: si Windows muestra
"Windows protegió su PC", pulsa "Más información" y luego "Ejecutar de todas formas".

## Ejecutar desde el código

Requiere Python 3.12 o superior.

```
pip install PySide6 Pillow
python main.py
python main.py --autoprueba <carpeta>
```

Para generar la memoria en PDF hace falta [Tectonic](https://tectonic-typesetting.github.io/) (el instalador ya lo incluye).
Pruebas: `pip install pytest pymupdf matplotlib` y `python -m pytest -q`.

## Licencia

MIT. Consulta `LICENSE`. El instalador incluye componentes de terceros (Qt for Python bajo LGPL-3.0, Pillow, Tectonic);
sus avisos están en la carpeta `licencias` del programa instalado.
