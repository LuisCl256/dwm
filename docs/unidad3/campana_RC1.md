# Campaña U3-RC1

No cambia la aplicación I5. Cambian los instrumentos de prueba y documentación. P07 incorpora los tres negativos del protocolo y espera el mensaje del campo, en lugar de depender solo del mensaje general; revisión 1.4. P24 explicita el rechazo del JWT previo, añadido en I5. Todas las suites etiquetan RC1.

Desde raíz, sin otras compras simultáneas, sin borrar volúmenes o secretos, ejecutar en orden:

```powershell
python scripts/control_rc1.py iniciar
python scripts/validar_catalogo_i1.py
python scripts/validar_cuenta_i2.py
python scripts/validar_compra_i3.py
python scripts/validar_admin_i4.py
python scripts/validar_admin_i4.py --viewport movil
python scripts/validar_seguridad_i5.py
python scripts/control_rc1.py resumen
```

Cada caso en escritorio y móvil emulado: 6+10+22+8+8+10=64 ejecuciones, 32 casos distintos. Los contextos de navegador son nuevos; las cuentas y registros ficticios se retienen; el stock se restaura lógicamente. Los contadores de Analytics se evalúan por diferencias, no se borran. P18 recrea Gateway con TTL temporal y restaura 1800. Verificar cada salida; si hay fallo detener y conservar evidencias, no cambiar la aplicación dentro de RC1. Si falla una restauración no continuar. Una prueba fallida conserva su clasificación aunque otra repetición pase en la misma campaña.

`control_rc1.py` no modifica evidencias existentes. Captura huellas SHA256 de código local e IDs de imágenes en inicio y resumen, estado de servicios y catálogo. No exporta configuración completa ni credenciales. No prueba criptográficamente que la imagen se construyó desde el código local ni monitoriza cambios intermedios; no editar código/reconstruir imágenes durante la campaña. Las recreaciones controladas con la misma imagen son esperadas. La clasificación es preliminar; falta revisar capturas, HTTP, persistencia, trazas y cobertura exacta de cada ficha antes de acreditar criterios o logro. El archivo de inicio no se sobrescribe.

Limitaciones: emulación de viewport, entorno local, simulación de pagos, datos históricos retenidos, no prueba de rendimiento ni auditoría exhaustiva de seguridad. La revisión de criterios debe identificar cualquier cobertura parcial y no reducir requisitos para aprobar. No enviar secrets/, .env, credenciales ni tokens.
