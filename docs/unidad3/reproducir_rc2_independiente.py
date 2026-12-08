"""Optional fresh-install campaign. Never modify historical evidence.
Not used to generate the delivered evidence. Uses same RC2 functional instruments.
"""
import argparse
import hashlib
import runpy
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import control_rc2 as transition

rc = transition.rc
rc.DEST = rc.EVID / "campana_RC2_independiente"
rc.BASE = rc.DEST / "inicio.json"
rc.VERSION = "U3-RC2"

def verify_fresh():
    now = rc.hashes()
    st = rc.state()
    for path in ("css/style.css", "mi-cuenta.html"):
        with urllib.request.urlopen("http://127.0.0.1:8080/" + path, timeout=20) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != now["frontend/" + path]:
            raise SystemExit("Frontend desplegado distinto del código local: " + path)
    return st

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("accion", choices=["iniciar", "responsivo", "resumen"])
    a = p.parse_args()
    if (rc.EVID / "campana_RC2" / "inicio.json").exists() or (rc.EVID / "campana_RC1" / "inicio.json").exists():
        raise SystemExit("Archivar las evidencias históricas fuera de esta copia antes de reproducir.")
    if a.accion == "iniciar":
        if rc.BASE.exists():
            raise SystemExit("Campaña independiente ya iniciada.")
        st = verify_fresh()
        rc.DEST.mkdir(parents=True, exist_ok=True)
        rc.dump(rc.BASE, {"version": rc.VERSION, "fecha": rc.datetime.now().astimezone().isoformat(),
                         "codigo_sha256": rc.hashes(), "estado": st, "runs_previos": sorted(rc.folders()),
                         "alcance": "Reproducción independiente, no se compara con IDs históricos de RC1."})
        print("Campaña independiente registrada.")
    else:
        baseline = rc.read(rc.BASE)
        if verify_fresh() != baseline["estado"] or rc.hashes() != baseline["codigo_sha256"]:
            raise SystemExit("Línea base independiente distinta.")
        if a.accion == "resumen":
            rc.summary()
        else:
            # Reuse the measured UI instrument, replacing only the historical comparison
            # against RC1 with a comparison against this fresh campaign.
            transition.verify = verify_fresh
            script = ROOT / "docs" / "unidad3" / "validar_responsivo_rc2_rev2.py"
            sys.argv = [str(script)]
            runpy.run_path(str(script), run_name="__main__")

if __name__ == "__main__":
    main()
