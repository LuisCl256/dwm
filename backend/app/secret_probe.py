"""Local read-only negative/positive test; prints status and booleans only."""
import json
import os
from pathlib import Path
import httpx


def main():
    identity = os.environ['SECRET_IDENTITY']
    assert identity == 'inventory', 'Ejecutar solo desde inventory'
    token = Path('/run/secrets/sm-token').read_text().strip()
    base = os.environ['SECRET_MANAGER_URL'] + '/v1/secrets/'
    headers = {'X-Service-Identity': identity, 'Authorization': 'Bearer ' + token}
    with httpx.Client(timeout=5, trust_env=False) as client:
        tests = [('own', 'mongo-inventory-password', headers),
                 ('forbidden', 'jwt_private.pem', headers),
                 ('spoofed', 'jwt_private.pem', {**headers, 'X-Service-Identity': 'gateway'}),
                 ('anonymous', 'mongo-inventory-password', {}),
                 ('unknown', 'not-a-secret', headers)]
        result = {}
        for label, name, h in tests:
            r = client.get(base + name, headers=h)
            result[label] = {'status': r.status_code, 'value_present': 'value' in r.json()}
    print(json.dumps(result))

if __name__ == '__main__':
    main()
