# Indicadores y consolidación — criterio previo v1.0

Universo de diseño U3-B1: 14 requisitos, 14 criterios de aceptación, 32 pruebas distintas. Los requisitos F01–F13 conservan identificadores B0; F14 incorpora el requisito transversal. Las repeticiones de pruebas críticas no aumentan el denominador de pruebas distintas.

Consolidar exclusivamente ejecuciones de la misma versión final y condiciones declaradas. Si una prueba tiene resultados mixtos aprobado/fallido, clasificarla fallida (intermitente) y conservar ambas ejecuciones. Si solo hay aprobaciones pero falta una repetición o variante obligatoria, clasificarla bloqueada si hubo impedimento o no ejecutada si quedó sin intentar; reportar la ejecución parcial por separado. Si una ejecución falla, no ocultarla porque otra esté bloqueada. Una corrección en versión nueva conserva el resultado de la versión anterior en su registro. Para la versión final, contar una sola vez cada prueba distinta. Para cada requisito, exigir todos los criterios y pruebas asociados con evidencia suficiente y cobertura obligatoria completa; si faltan pruebas, clasificar parcial o no demostrado según evidencia disponible.

| Indicador | Cálculo según guía | Estado inicial de planificación |
|---|---|---|
| Cobertura del diseño | requisitos con criterio y prueba / requisitos en alcance × 100 | 14/14 = 100% de diseño preliminar, sujeto a revisión del equipo |
| Ejecución del plan | pruebas distintas aprobadas o fallidas / pruebas planificadas × 100 | 0/32 = 0% |
| Aprobación observada | aprobadas / (aprobadas + fallidas) × 100 | No calculable: denominador cero |
| Logro demostrado | requisitos completamente acreditados / requisitos en alcance × 100 | 0/14 = 0% |

Conteo inicial: 0 aprobadas, 0 fallidas, 0 bloqueadas, 32 no ejecutadas, 0 ejecuciones funcionales registradas. No son resultados de la versión final ni significan que el código no funcione. La aprobación y el logro se actualizarán solo con evidencia real. No se mide rendimiento ni se extrapola confiabilidad de producción.
