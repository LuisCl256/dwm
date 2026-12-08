# Auditoría documental de U3-RC1

**Material recibido:** `Evidencias_Flor_y_Vida.zip` (185 RUN, 2360 archivos; 1867 JSON, 300 PNG) y `Documentacion_Flor_y_Vida.zip` (35 archivos). Ambos ZIP superan validación CRC; todos los JSON se parsearon y los PNG se verificaron. Se verificó existencia y coherencia de RUN001–185, 64 huellas de los registros originales y las tres huellas de inicio/resumen/CSV de la campaña. El código se reconstruyó de I1 y los parches sucesivos I2–RC1/P07; los 66 archivos con huella en el inicio de la revalidación coinciden byte a byte. Estados iniciales de RC1 y revalidación coinciden. El control local declara estado final coincidente. Esto acredita coincidencia documental del código distribuido y de las imágenes registradas, no una reconstrucción independiente de imágenes ni autenticidad criptográfica frente a alteración maliciosa.

## Método
1. Se conservaron los registros originales, con sus estados y revisiones. Se verificó que la campaña original cubre los 64 pares y la revalidación dos pares P07.
2. Se contrastaron respuestas/datos de las 64 ejecuciones favorables seleccionadas mediante comprobaciones específicas por caso: códigos HTTP, IDs, montos, estados, reservas, stock, eventos, tiempos JWT, redes, ACL y trazas. Los archivos examinados se listan en `revision_documental_RC1.csv`.
3. Se revisaron en mosaicos las 118 capturas RC1/revalidación (incluidas las dos fallidas); se ampliaron capturas seleccionadas. Los mosaicos no permiten leer cada campo de las páginas completas muy extensas. Se midió el ancho real de las capturas móviles; se detectó desborde horizontal.
4. Se buscó en archivos de texto de evidencias patrones de JWT completo, PEM privada, hash bcrypt y URI Mongo con contraseña. No hubo coincidencias. Esto no certifica ausencia absoluta de secretos o PII en todos los formatos ni sustituye revisión previa a compartir.
5. Se consolidaron conclusiones por requisito de forma conservadora. No se ejecutó Docker en el entorno de revisión.

## Hallazgos y límites

| Hallazgo | Evidencia | Acción complementaria |
|---|---|---|
| R08: baja pública comprobada, no documento interno posbaja | RUN158/166 `desactivar.json`, `producto_oculto.json`, `catalogo_independiente.json` | Consulta privada de solo lectura de los dos IDs exactos en Inventory; registrar `id`, `activo`, `precio`, `stock`, sin credenciales. |
| R09: empleado no probado | RUN159/167 `rol_admin.json`, `pedido_entregado.json` | Crear cuenta employee por CLI; comprobar menú solo Pedidos y transición permitida con fixture separado. |
| R11: empleado no probado | RUN161/169 y RUN165/173 | Intentar PATCH de un pago pendiente ficticio con employee, esperar 403; consultar como admin antes/después. |
| R12: trazas de productor/consumidor ausentes | RUN163/171 `eventos_0.json`, `eventos_detenido.json`, `metricas_antes.json`, `metricas_despues.json`, `ranking_*`, `trazas.txt` | Recoger logs pertinentes si todavía existen; si no, repetir P27 en campaña adicional identificada y capturar trazas saneadas. No inventar logs. |
| INC-008: horizontal overflow | RUN147 `pedido.png` 603 px, RUN185 `validacion_fecha.png` 435 px, viewport 390 px; `revision_documental_RC1.csv` | Protocolo manual responsivo; eventual corrección CSS requeriría nueva versión y regresión de flujos afectados. |

**Importante:** P22 y P27 superaron las aserciones automatizadas y sus respuestas corroboran el comportamiento principal. Las conclusiones parciales obedecen a la evidencia adicional exigida por el criterio/protocolo, no a una falla del backend demostrada. Las pruebas de empleado son complementos a R09/R11, no nuevos casos retrospectivamente añadidos al denominador 32. R01/R04/R06 y otros criterios comerciales están respaldados en su alcance funcional, pero la experiencia móvil tiene una limitación real y no se declara conformidad responsiva completa. Las capturas muestran páginas completas, no equivalen a interacción física. Los datos iniciales se controlaron por caso: 9 productos stock 20, fixtures únicos y restauración lógica, no borrado integral de cuentas/pedidos/eventos. En particular Analytics usa deltas, no valores absolutos de una instalación vacía.

## Cadena probatoria ilustrativa
- RUN136: `pedido_post.json` → `pedido_independiente.json` → `reserva_independiente.json` → `stock_reservado.json` → `limpieza_stock.json`; `pedido.png` y `trazas.txt`. Pedido FV-2026-9C13D0402EA4, 2 Aurora, $37.980, 20→18→20.
- RUN142: `graphql_ui.json` y `pedido_independiente.json`/`pago_independiente.json` coinciden por número e ID de pago.
- RUN163: `metricas_antes.json` y `metricas_despues.json`: pedidos 77→78, importes 2.443.720→2.481.700, pagos 5→6, ingresos simulados 78.960→116.940; ranking Aurora 128→130. `eventos_detenido.json` vacío y `eventos_0.json` dos eventos luego de recuperación.
- RUN176: `control_trazabilidad.json` y `traza_pedido.txt` vinculan Gateway/Auth/Orders/Inventory con X-Request-ID 9da07b3c1690; pedido FV-2026-386EF7B8AB60.
- RUN178: `login_ttl_tiempos.json` (20 s), `expiracion.json` (observación posterior a exp), `perfil_expirado.json` 401, `relogin_normal_tiempos.json` (1800 s).
- RUN184/185: tres HTTP 422 independientes y capturas de validación; listas vacías y stock 20 después de cada control UI y HTTP; RUN139/150 se mantienen fallidos.

Los originales se encuentran bajo `evidencias/`, indexados por `indice_evidencias.csv`. No se trasladaron afirmaciones de U2 ni se reetiquetaron RUN históricos. La revisión es asistida y debe ser verificada por el integrante antes de presentar. La identidad nominal y contribuciones de otros integrantes no se han inventado.
