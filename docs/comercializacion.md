# Comercialización de ZeroSlope (definido el 21/12/2026)

Decisiones del autor (no reabrir sin que las pida):

| Tema | Decisión |
|---|---|
| Modelo | **Pago único, sin renovación.** El cliente compra una licencia perpetua de la versión mayor vigente (1.x). Las versiones mayores nuevas (2.0) se venden aparte, con descuento a clientes existentes. |
| Prueba | **Sin prueba en el programa.** Se muestra con video, un proyecto de ejemplo y la memoria de ejemplo (`taludes/ayuda/Memoria_ejemplo.pdf`). |
| Activación | **Clave en línea una vez, luego sin internet.** La clave se activa en la computadora y deja un archivo de licencia firmado; el programa trabaja sin conexión y vuelve a verificar solo cada cierto tiempo (por definir, p. ej. 30 días de gracia). |

## Consecuencias para el diseño
- Sin prueba, el programa sin licencia debe abrir y mostrar el modo Modelo y los proyectos de ejemplo, pero bloquear el cálculo y la memoria hasta activar (por definir).
- Sin renovación anual, el ingreso depende de ventas nuevas y de versiones mayores: conviene un precio inicial que lo refleje.
- Cada licencia admite un número limitado de computadoras (por definir, p. ej. 2) y se puede desactivar una para pasarla a otra.
- El archivo `.talud` y el cálculo no cambian; la licencia solo habilita funciones.

## Cobro: proveedor (a verificar antes de decidir)
Hallazgos de la búsqueda del 21/12/2026 (fuentes de terceros salvo que se indique; verificar en las páginas oficiales):
- **Lemon Squeezy se cierra:** dejó de aceptar tiendas nuevas el 16/11/2026 y deja de procesar pagos el 31/03/2027. Descartado.
- **Polar:** comerciante de registro (se encarga de los impuestos), con claves de licencia incluidas (activar, validar y desactivar por API) y pagos vía Stripe Connect; Ecuador figura entre los países de cobro según un agregador. Su validación es por API en línea: encaja con "activar en línea una vez". Comisión citada por un tercero: 4 % + 0.40 USD (verificar en la página oficial de tarifas).
- **Paddle:** comerciante de registro; su documentación lista Ecuador como país donde se puede vender, pero no se encontró confirmado el pago a vendedores en Ecuador; no trae claves de licencia propias (habría que sumar Keygen u otro).
- **Freemius:** comerciante de registro con licencias y pagos por PayPal, transferencia, Wise o Payoneer en Ecuador, según su documentación.
- **Keygen** (solo licencias, sin cobro): plan desde unos 49 USD al mes, con licencias perpetuas y sin conexión; no resuelve los impuestos.
- **Camino recomendado:** Polar (cobro, impuestos y claves en una sola pieza), pendiente de confirmar con su soporte el pago a una cuenta en Ecuador y las tarifas.

## Pendientes de definir
Precio (y descuento de lanzamiento), número de computadoras por licencia, comportamiento exacto sin licencia, proveedor de cobro, términos de uso y política de reembolso, factura electrónica en Ecuador (consultar con un contador).
