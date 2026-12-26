# Distribución de ZeroSlope (actualizado el 26/12/2026)

Este documento reemplaza al de 21/12/2026 (pago único, activación por clave y proveedor de cobro), que ya no aplica.
Decisiones del autor (no reabrir sin que las pida):

| Tema | Decisión |
|---|---|
| Modelo | **Gratuito.** ZeroSlope no se vende: no hay precio, ni licencias por clave, ni activación, ni proveedor de cobro. |
| Licencia | **MIT** (código abierto), "Copyright (c) 2026 COTA CERO INGENIERÍA". Texto en `LICENSE` (raíz) y en `instalador/licencia.txt`. |
| Código | Repositorio público `https://github.com/racalleo/ZeroSlope` (por crear y publicar). |
| Instalador | `Setup_ZeroSlope_1.0.0.exe`, publicado como archivo de una "release" de GitHub, igual que ZeroBeam. Sin firma digital: el LEEME explica el aviso "Windows protegió su PC". |
| Descarga | Desde la web de COTA CERO (cotacero.xyz) con **cuenta obligatoria** (usuario, correo, país y teléfono; sin verificar); el botón de descarga apunta al `.exe` de la release. |
| Versión | 1.0.0 (el programa y la web). |

## Consecuencias para el diseño
- El programa no tiene licencia, prueba ni activación: abre y calcula completo, sin conexión. No envía datos a internet.
- La cuenta de la web sirve para conocer a los usuarios, no para habilitar funciones: el `.exe` en GitHub es público y
  se puede descargar sin cuenta; la web es la vía recomendada.
- El `.talud` y el cálculo no cambian.
- El menú Ayuda abre los PDF incluidos (manual, validación, revisión normativa y memoria de ejemplo).

## Construcción del instalador
`python instalador/construir.py [--sin-ayuda]` (PyInstaller 6.22.3 + Inno Setup 6, Tectonic en `C:\Users\andre\tools\tectonic`).
Genera `instalador/salida/Setup_ZeroSlope_1.0.0.exe` y antes corre la autoprueba del programa empaquetado.

## Pendientes
Crear el repositorio de GitHub y subir el código, publicar la release con el `.exe`, publicar la web con cuentas y
enlazar el botón de descarga, firma digital del instalador (opcional, cuesta dinero), términos de uso y política de
privacidad de la web (datos de las cuentas).
