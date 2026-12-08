# Indicadores finales — U3-RC2 (8 de diciembre de 2026)

La rúbrica define aprobación observada por **prueba distinta**, no por número de RUN. Se utiliza exclusivamente la campaña P01–P32 de RC2 para los indicadores de ejecución y aprobación.

| Indicador | Fórmula | Resultado |
|---|---|---:|
| Cobertura del diseño | requisitos con criterio y prueba / total | 14/14 = 100% |
| Ejecución del plan | pruebas distintas ejecutadas (aprobadas o fallidas) / planificadas | 32/32 = 100% |
| Aprobación observada | pruebas distintas aprobadas / ejecutadas | 32/32 = 100% |
| Logro demostrado | requisitos acreditados documentalmente / total | 14/14 = 100% (alcance funcional evaluado) |

El último resultado es un juicio documental, no una calificación. R08/R09/R11/R12 incorporan los cinco controles complementarios de RC1, identificados con su versión: backend, configuración e imágenes no frontend coinciden con RC2; RC2 repite el protocolo y verifica panel empleado. No se presentan esos cinco controles como ejecuciones de RC2. RC2 aporta 64/64 ejecuciones favorables y 0 fallidas/bloqueadas/incompletas. Los 66 controles visuales de revisión 2.0 (33 por viewport) son adicionales; los dos fallos del instrumento original se conservan, fuera del denominador P01–P32.

Histórico: RC1 original 31/32 casos, 62/64 ejecuciones; RC1 más revalidación P07: 32/32 casos seleccionados, 64/66 ejecuciones favorables (96,97%). Total histórico RUN001–249: 222 favorables y 27 fallidas, sin sumar al indicador final. Complementos RC1: 5 favorables; responsivo RC2: 2 fallidas originales y 2 favorables rev 2.0, separados de los RUN. Los estados originales no se modifican.

Ver `matriz_trazabilidad.csv`, `conclusiones.csv`, `revision_documental_RC2.csv` y `revision_evidencias.md`. Las limitaciones de datos sintéticos, emulación, ausencia de pruebas de carga/concurrencia y seguridad de producción se mantienen.
