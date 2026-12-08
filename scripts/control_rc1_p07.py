"""Supplemental P07 instrument-only revalidation. Keep original RC1 intact."""
import argparse
import hashlib
from datetime import datetime
import control_rc1 as rc

DEST = rc.EVID / 'campana_RC1_P07_rev15'
BASE = DEST / 'inicio.json'
SCRIPT = 'scripts/validar_compra_i3.py'
SELF = 'scripts/control_rc1_p07.py'
OLD = '4ecbb591874f84e7b2c07b8b046527aa2eb8a1d8d780d4e200e62caa7f7eb279'
NEW = 'a5bd5ea69121a0688cec093942aef0606c759bb8f632f6c18e5463c3228b5545'
APPROVED = 'Aprobada preliminar'
FAILED = 'Fallida (incluye intermitencia)'


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_original():
    base = rc.read(rc.BASE)
    summary_path = rc.DEST / 'resumen_preliminar.json'
    report = rc.read(summary_path)
    require(base['version'] == report['version'] == rc.VERSION and report['linea_base_coincide'], 'RC1 original no consolidada con integridad.')
    require(report['pares_cubiertos'] == 64 and report['ejecuciones_validas'] == 64 and not report['incidencias_registro'], 'RC1 original incompleta o con registros inconsistentes.')
    cases = {r['prueba']: r for r in report['casos']}
    require(set(cases) == set(rc.CASES) and all(r['estado'] == (FAILED if c == 'P07' else APPROVED) for c,r in cases.items()), 'Hay incidencias distintas de P07; revisar antes de revalidar.')
    for view in ('escritorio','movil'):
        require(len(cases['P07'][view]) == 1 and cases['P07'][view][0][1].startswith('fallida'), 'P07 original no coincide con los dos fallos reportados.')
    names = {n for r in cases.values() for v in ('escritorio','movil') for n,s in r[v]}
    require(len(names) == 64, 'La campaña original no contiene 64 RUN únicos.')
    require(base['codigo_sha256'].get(SCRIPT) == OLD, 'El script original no corresponde a la revisión 1.4 distribuida.')
    actual = rc.hashes()
    require(actual.get(SCRIPT) == NEW and SELF in actual, 'No se ha instalado exactamente la revisión 1.5 distribuida.')
    compare = dict(actual); compare.pop(SELF); compare[SCRIPT] = OLD
    require(compare == base['codigo_sha256'], 'Cambios adicionales respecto a RC1. No continuar.')
    current = rc.state()
    require(current == base['estado'], 'Cambió el estado controlado de la aplicación respecto a RC1.')
    original_hashes = {n: fingerprint(rc.EVID/n/'registro.json') for n in sorted(names)}
    for view in ('escritorio','movil'):
        name = cases['P07'][view][0][0]
        record = rc.read(rc.EVID/name/'registro.json')
        require(record.get('revision_prueba') == '1.4' and 'UnboundLocalError' in record.get('observado',''), 'El fallo original P07 no coincide con el diagnóstico de alcance local.')
    return {'codigo_sha256': actual, 'estado': current, 'original_inicio_sha256': fingerprint(rc.BASE), 'original_resumen_sha256': fingerprint(summary_path), 'original_csv_sha256': fingerprint(rc.DEST/'ejecuciones_preliminares.csv'), 'original_registros_sha256': original_hashes}, names


def start():
    require(not BASE.exists(), 'Revalidación ya iniciada; no se sobrescribe su línea base.')
    control, names = check_original()
    require(rc.folders() == set(rc.read(rc.BASE)['runs_previos']) | names, 'Hay RUN adicionales después de RC1; revisar antes de iniciar.')
    DEST.mkdir(parents=True, exist_ok=True)
    rc.dump(BASE, {'version_aplicacion': rc.VERSION, 'revision_prueba': '1.5', 'fecha': datetime.now().astimezone().isoformat(), 'control': control, 'runs_previos': sorted(rc.folders()), 'alcance': 'Solo P07; aplicación e imágenes sin cambios. Los fallos originales se conservan.'})
    print('Revalidación complementaria P07 registrada. Solo 2 ejecuciones previstas.')


def summary():
    b = rc.read(BASE)
    control, _ = check_original()
    require(control == b['control'], 'Cambió la línea base o los registros originales; no consolidar.')
    rows = []
    for name in sorted(rc.folders() - set(b['runs_previos'])):
        r = rc.read(rc.EVID/name/'registro.json')
        require(r['RUN'] == name and r['prueba'] == 'P07' and r['version'] == rc.VERSION and r.get('revision_prueba') == '1.5', 'RUN no pertenece a esta revalidación: '+name)
        v = f"{r['viewport']['width']}x{r['viewport']['height']}"
        require(v in rc.VIEWS, 'Viewport inesperado: '+name)
        rows.append({'RUN':name, 'viewport':v, 'estado':r['estado'], 'observado':r.get('observado',''), 'restauracion':r.get('restauracion',''), 'registro':f'evidencias/{name}/registro.json'})
    ok = len(rows) == 2 and {r['viewport'] for r in rows} == rc.VIEWS and all(r['estado'].startswith('aprobada') and r['restauracion'].startswith('stock 20;') for r in rows)
    report = {'version_aplicacion':rc.VERSION,'revision_prueba':'1.5','fecha':datetime.now().astimezone().isoformat(),'linea_base_coincide':True,'estado':'Aprobada preliminar' if ok else 'No aprobada/incompleta','ejecuciones':rows,'campana_original':'evidencias/campana_RC1/resumen_preliminar.json','nota':'No reemplaza ni recalifica RUN139/RUN150. Revisión humana de las evidencias pendiente.'}
    rc.dump(DEST/'resumen_preliminar.json',report)
    import json
    print(json.dumps(report,ensure_ascii=False,indent=2))
    if not ok: raise SystemExit(1)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('accion', choices=['iniciar','resumen']); a=p.parse_args()
    start() if a.accion == 'iniciar' else summary()
