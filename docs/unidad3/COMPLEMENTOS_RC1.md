> Nota de cierre: documento de procedimiento histórico. Resultados efectivamente ejecutados y revisados en `revision_evidencias.md` y `registro_complementarios.csv`. La revisión visual final fue selectiva, no una ejecución manual exhaustiva.

# Complementos de evidencia RC1 (C1.0)

No modifica aplicación, scripts originales ni RUN001–185. El instrumento se instala bajo `docs/unidad3/`, fuera del alcance del hash original, y registra su propia huella. Comprueba el control de RC1/P07 y el estado de Docker antes y después de la tanda. No modifica secretos. Los resultados son preliminares, requieren revisión documental y no alteran el denominador de 32 casos.

- C08: consulta privada de solo lectura, por los IDs obtenidos de RUN158 y RUN166, con proyección exclusiva de id, activo, precio y stock. No crea productos.
- C09_11: dos recorridos (escritorio/móvil) con cliente, producto y pedido/pago ficticios únicos. Empleado creado por CLI privada; verifica rol, menú exclusivo Pedidos, lectura, transición en UI y rechazo HTTP 403 de aprobación de pago. Consulta como admin antes/después; cancela pedido y desactiva fixture; conserva pago pendiente histórico.
- C12: dos recorridos con Aurora y consumidor detenido temporalmente, pedido/pago aprobados simulados, confirmación de outbox y event_id antes de reiniciar, igualdad de event_id con eventos almacenados después, deltas de métricas y logs agregados de ambos productores y consumidor. Los logs existentes no contienen event_id: la correlación individual proviene de Mongo, no de los logs. No se declara prueba exhaustiva de STOMP ni SLA. Restablece stock y conserva datos ficticios. Si una prueba falla, detiene la tanda.

Ejecutar desde raíz:

```
python docs/unidad3/validar_complementos_rc1.py --caso C08
python docs/unidad3/validar_complementos_rc1.py --caso C09_11
python docs/unidad3/validar_complementos_rc1.py --caso C12
```

O ejecutar una sola tanda con `--caso todos` (predeterminado), después de crear una cuenta employee por `docker compose -p flor-vida-u3-test exec clients python -m app.admin_cli`. Contraseñas introducidas por getpass, no guardadas. Usar solo cuentas ficticias; no operar tienda en paralelo. En caso de interrupción, comprobar `docker compose -p flor-vida-u3-test ps -a` y stock Aurora; no borrar registros ni datos.

Los artefactos se almacenan en `evidencias/complementos_RC1/` con identificadores independientes. Revisar antes de compartir; no incluir `secrets/`. El instrumento se verificó sintácticamente y se contrastó con los contratos y helpers existentes; aún no ha sido ejecutado contra Docker local. INC-008 permanece pendiente, se resolverá con una nueva línea base de aplicación si se cambia CSS/HTML/JS.
