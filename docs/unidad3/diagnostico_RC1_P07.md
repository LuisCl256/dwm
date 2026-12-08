# INC-007 — Error del instrumento P07 en RC1

RUN139 y RUN150 (rev. 1.4) reportaron `UnboundLocalError` en el paso UI teléfono. La revisión del código confirma que `import re` dentro de la rama P30 de `run()` convierte `re` en variable local para toda la función, pese a la importación global. P07 usa `re.compile` antes de inicializar esa variable local. Se elimina exclusivamente la importación redundante y se cambia la revisión de prueba a 1.5. No se modifica la aplicación ni los controles/criterios de P07.

Primero completar y consolidar la campaña original sin modificar archivos, siempre que las restauraciones sean correctas y no aparezcan otros fallos. Conservar los 64 RUN y la clasificación de P07 como fallida. Solo después extraer este parche. Registrar la revalidación complementaria, que comprueba las huellas originales (solo se permite el cambio de script y la adición del controlador), estado de aplicación e imágenes, y huellas de registros y resumen originales.

```powershell
python scripts/control_rc1_p07.py iniciar
python scripts/validar_compra_i3.py --caso P07 --viewport ambos
python scripts/control_rc1_p07.py resumen
```

La revisión 1.5 no se mezcla dentro del resumen original RC1. El resumen complementario se guarda en `evidencias/campana_RC1_P07_rev15/`. Si aparecen más errores, no sobrescribir ni eliminar registros; investigar por separado. Mantener las seis comprobaciones negativas de UI y HTTP y los controles de stock/pedidos. No considerar la aprobación preliminar como logro demostrado hasta revisar artefactos. La revalidación es independiente y no demuestra ausencia universal de defectos. No se ha ejecutado contra el Docker del usuario.
