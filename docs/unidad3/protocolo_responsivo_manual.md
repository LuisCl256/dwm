> Nota de cierre: documento de procedimiento histórico. Resultados efectivamente ejecutados y revisados en `revision_evidencias.md` y `registro_complementarios.csv`. La revisión visual final fue selectiva, no una ejecución manual exhaustiva.

# Comprobación manual de interfaz responsiva (pendiente de ejecución)

No sustituye los RUN automatizados. Usar entorno ficticio, Chromium, escritorio 1440×900 y emulación móvil 390×844, zoom 100%, navegador sin extensiones. Registrar fecha/hora, Luis u otro ejecutor real, versión, dimensiones, pantalla y resultado observado. Capturar **viewport** además de página completa; no incluir contraseñas/JWT ni datos reales. No etiquetar como aprobada sin observar. Usar cuentas y productos ficticios; cancelar pedidos de prueba cuando corresponda.

| ID | Pantalla/acción | Criterio manual | Estado |
|---|---|---|---|
| UI01 | Catálogo, filtros, menú | Botones visibles y accesibles, no scroll horizontal no intencional; filtros navegables | Pendiente; hay antecedente de desborde |
| UI02 | Mi cuenta, sesión y perfil | Formularios y mensajes legibles; cerrar sesión accesible | Pendiente |
| UI03 | Pedido: teléfono, fecha, cantidad | Etiquetas y errores legibles; botón visible/alcanzable; no solapamiento que impida acción | Pendiente |
| UI04 | Confirmación/pago/historial | Correo largo y número de pedido ajustan al ancho; monto/estados y botones accesibles | INC-008 observado en RUN147; pendiente revalidación |
| UI05 | Administración: cinco módulos admin y Pedidos employee | Navegación accesible, listas y detalles legibles; acciones por rol | Pendiente |

Para cada pantalla, en DevTools Console (sin acceder a almacenamiento ni credenciales):
```javascript
({viewport: innerWidth, documento: document.documentElement.scrollWidth, desborde: document.documentElement.scrollWidth > innerWidth})
```
Registrar resultado, captura del viewport y controles revisados. Las capturas de RC1 de 435–606 px con viewport 390 px motivan INC-008; no deben corregirse ni recortarse para ocultar el problema. Si se modifica CSS/HTML/JS, identificar nueva versión, nueva línea base y repetir los recorridos afectados y controles de regresión. No modificar huellas ni sobrescribir RUN de RC1.
