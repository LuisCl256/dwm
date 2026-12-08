# U3-I4 — revisión 1.1 del instrumento administrativo

RUN085 (P22, escritorio, revisión 1.0) fue reportada aprobada preliminarmente: CRUD 201/200/200 y 404 público tras desactivar. Pendiente revisión de evidencia original.

Python 3.14 emitió SyntaxWarning por `return` dentro de `finally`. Se confirma la construcción en el código. Se mueve el retorno al final de la función, fuera del bloque `finally`, para evitar suprimir excepciones no manejadas. Se conserva la lógica de limpieza, los criterios y los estados registrados. No se modifica frontend, backend ni datos. Las futuras ejecuciones se identifican con revisión 1.1.

Comprobaciones estáticas: compilación Python y estructura AST del retorno. Ejecución real de la revisión 1.1 pendiente. Conservar RUN085 y ejecutar las suites de escritorio y móvil; no mezclar los registros ni borrar evidencia histórica.
