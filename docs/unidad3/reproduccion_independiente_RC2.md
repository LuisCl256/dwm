# Reproducción independiente de U3-RC2

Los registros distribuidos corresponden a la instalación original y no se sobrescriben. `scripts/control_rc2.py` verifica específicamente la transición RC1→RC2 (IDs históricos). No se exige que una instalación nueva reproduzca esos IDs.

Para generar una campaña independiente, utilizar una copia del proyecto y archivar su carpeta `evidencias/` fuera de la copia. Usar únicamente un entorno ficticio, con los puertos libres, y conservar volúmenes que no se desean perder. Seguir el arranque del README (incluidas identidades admin y employee). No copiar secretos originales.

Se incluye un controlador **opcional nuevo**, ubicado fuera del código/instrumentos sujetos a las huellas de la campaña histórica. Reutiliza los controles de estado, huellas, resumen y el instrumento visual rev 2.0, pero registra una línea base propia en `evidencias/campana_RC2_independiente/` en vez de exigir los IDs de RC1. Validación sintáctica realizada; no ejecutado contra Docker por el revisor, no forma parte de los resultados de la campaña entregada.

```powershell
python docs/unidad3/reproducir_rc2_independiente.py iniciar
python docs/unidad3/reproducir_rc2_independiente.py responsivo
python scripts/validar_catalogo_i1.py
python scripts/validar_cuenta_i2.py
python scripts/validar_compra_i3.py
python scripts/validar_admin_i4.py
python scripts/validar_admin_i4.py --viewport movil
python scripts/validar_seguridad_i5.py
python docs/unidad3/reproducir_rc2_independiente.py resumen
```

Detenerse ante fallos; conservar resultados. No operar la tienda durante las pruebas. Verificar servicios, TTL y stock al finalizar. Los complementos históricos C08/C09_11/C12 no se ejecutan en este controlador: dependen de fixtures y de la línea base RC1 original. Su procedimiento y evidencia quedan disponibles para consulta; una nueva prueba complementaria requiere fixtures propios. No atribuir los resultados de una nueva instalación a la campaña original. No usar `down -v` en una instalación que se quiere preservar.
