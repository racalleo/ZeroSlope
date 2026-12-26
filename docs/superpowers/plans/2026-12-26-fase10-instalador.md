# Fase 10 - Instalador de ZeroSlope (plan)

**Meta:** `instalador/salida/Setup_ZeroSlope_1.0.0.exe` (Inno Setup 6 + PyInstaller, modo carpeta), igual que ZeroBeam.
**Modelo de referencia (copiar y adaptar, solo leer):** `C:\Users\andre\Desktop\Python_Codes\Beam_Design_py\instalador\`
(`construir.py`, `zerobeam.spec`, `zerobeam.iss`, `icono.py`, `imagenes.py`, `terceros.py`, `licencias_base/`,
`version_info.txt`, `LEEME_INSTALACION.txt`, `licencia.txt`, `tectonic_cache/`). No modificar nada de ZeroBeam.

## Decisiones ya tomadas (no reabrir)
- Licencia **MIT**, software gratuito. `licencia.txt` del instalador = texto MIT con "Copyright (c) 2026 COTA CERO
  INGENIERÍA". Crear también `LICENSE` (mismo texto) en la raíz del repositorio.
- Versión del producto: **1.0.0** (la web ya la anuncia). Cambiar `VERSION` en `taludes/version.py` y `pyproject.toml`
  y buscar con Grep otros textos con "0.5.0" (pruebas incluidas) para actualizarlos.
- Instalación en `{autopf}\ZeroSlope`, `PrivilegesRequired=admin`, 64 bits, idioma español, sin componentes opcionales
  (no hay plugin de Revit). Acceso directo al Escritorio como tarea. `AppId` nuevo (GUID propio).
- URLs: `https://github.com/racalleo/ZeroSlope` (+ `/issues`, `/releases`).
- Se borra `{localappdata}\ZeroSlope` al desinstalar (como ZeroBeam).
- Sin firma digital: el LEEME explica el aviso "Windows protegió su PC", igual que el de ZeroBeam.
- Marca COTA CERO en el asistente (verde #08FE75 con negro), sin " · " como separador.

## Archivos (todos en `instalador/` salvo indicación)
| Archivo | Contenido |
|---|---|
| `zeroslope.spec` | PyInstaller carpeta `ZeroSlope`. `datas`: `taludes/gui/recursos`, `instalador/tectonic_cache` -> `taludes/tectonic_cache`, `tectonic.exe` (`C:\Users\andre\tools\tectonic\tectonic.exe`) -> `taludes/bin`. Ícono `taludes/gui/recursos/zeroslope.ico`. `console=False`. Excluir tkinter, pytest, matplotlib, numpy, scipy, pandas y los módulos de PySide6 que excluye ZeroBeam. Comprobar con la autoprueba que no falte ningún import (Pillow sí va) |
| `zeroslope.iss` | adaptado de `zerobeam.iss` sin plugin ni `[Code]` de Revit; `OutputBaseFilename=Setup_ZeroSlope_{#Version}` |
| `construir.py` | pasos: ícono/imágenes, PDF de ayuda (`--sin-ayuda` si ya están los 4 de `taludes/ayuda/`), PyInstaller, copiar `taludes/ayuda/*.pdf` (solo los PDF, no las carpetas `_archivos`) a `dist/ZeroSlope/ayuda`, licencia y avisos de terceros, **autoprueba del .exe empaquetado** (`ZeroSlope.exe --autoprueba <carpeta>`, debe dar código 0), Inno Setup |
| `icono.py`, `imagenes.py` | solo si hacen falta: el `.ico` ya existe (`zeroslope.ico`); generar `imagenes/asistente*.bmp` y `asistente_chico*.bmp` (164x314 y 55x58, y versiones 2x) con el logo/isotipo de `taludes/gui/recursos` y la marca COTA CERO |
| `terceros.py`, `licencias_base/` | avisos de licencias de lo que viaja dentro: PySide6/shiboken6 (LGPL-3.0, textos LGPL y GPL completos), Pillow, Tectonic (MIT), paquetes LaTeX de la caché (nota) y Python |
| `version_info.txt` | recurso de versión del .exe (ZeroSlope, 1.0.0, COTA CERO INGENIERÍA) |
| `LEEME_INSTALACION.txt`, `licencia.txt` | textos en español (con BOM UTF-8 al compilar); el LEEME sin plugin de Revit ni ETABS; dónde queda cada cosa (`%LOCALAPPDATA%\ZeroSlope`: perfil de empresa, caché, error.txt) |
| `tectonic_cache/` | **copiar** de ZeroBeam (45 MB) y comprobar con la autoprueba, sin internet, que la memoria compila. Si faltan paquetes que usa la memoria de ZeroSlope, calentar la caché compilando la memoria de ejemplo con `TECTONIC_CACHE_DIR` apuntando a una copia y copiar el resultado. No versionar en git: añadir `instalador/tectonic_cache/`, `instalador/dist/`, `instalador/build/`, `instalador/salida/` y `instalador/ayuda/` a `.gitignore` |

## Tareas (TDD donde aplique; un commit por tarea)
1. **Versión 1.0.0 y licencia MIT:** cambiar la versión, crear `LICENSE`, actualizar pruebas que mencionen la versión.
   Suite completa verde.
2. **Empaquetado PyInstaller:** `zeroslope.spec` + `terceros.py` + `licencias_base`; compilar y correr
   `dist\ZeroSlope\ZeroSlope.exe --autoprueba` (todos los pasos OK, incluida la memoria PDF). Reportar el tamaño.
3. **Instalador Inno Setup:** imágenes, `.iss`, LEEME, licencia, `construir.py`; generar `Setup_ZeroSlope_1.0.0.exe`.
4. **Prueba de instalación real (sin tocar la configuración del autor):** instalar en silencio en una carpeta temporal
   (`/VERYSILENT /DIR=<temporal>` ; si exige administrador y no se puede, decirlo y no forzar), correr la autoprueba del
   programa instalado, verificar que existen `ayuda\*.pdf`, `LICENCIA.txt` y `licencias`, y desinstalar. No ejecutar
   nada que escriba fuera de la carpeta temporal salvo lo que haga el instalador.
5. **Documentación:** `CLAUDE.md` (fila de la fase 10, comando `python instalador/construir.py`, mapa del instalador
   en 5 líneas), y reescribir `docs/comercializacion.md` al modelo real (gratis, MIT, cuenta obligatoria en la web).

## Reglas para el subagente
- Responder y comentar en español. Commits en español, terminan con `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`.
- Rama `fase10-instalador`. No hacer merge, no push, no crear repositorio de GitHub, no subir nada.
- Pruebas: nunca tocar el `%LOCALAPPDATA%\ZeroSlope` real (usa carpeta temporal); no usar `QT_QPA_PLATFORM=offscreen`.
- Los comandos largos (suite ~10 min, PyInstaller) en segundo plano.
- Reportar al final: tamaño del programa y del Setup, resultado de la autoprueba empaquetada y de la instalación real,
  "rulings" (desviaciones del plan) y cualquier cosa que no pudo verificar.

## Review Focus (para Opus)
Que el .exe empaquetado no dependa de nada del entorno de desarrollo (rutas absolutas, `Marco_Teorico`, matplotlib),
que la memoria PDF compile sin internet, que los avisos de licencias LGPL estén completos, y que el instalador no
escriba fuera de `{app}` y `%LOCALAPPDATA%\ZeroSlope`.
