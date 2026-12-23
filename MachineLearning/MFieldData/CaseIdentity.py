"""Cross-check field-file associations and excitation identity before pairing maps."""
import json
from .CasePaths import result_path


def validate_identity(case,fields):
    bz,j,z = (fields[k]['metadata'] for k in ('bz','j','z'))
    for key,expected in (('case_id',case.manifest.parent.name),('board',case.record['board']),
                         ('design',case.record['design']),('VCC_pin',case.record['VCC pin count']),
                         ('GND_pin',case.record['GND pin count'])):
        if z.get(key) != str(expected):
            raise ValueError(f'Mismatched {key} in {case.z}: expected {expected}, got {z.get(key)}')
    associations = json.loads(z.get('field_files_json','{}'))
    for key,path in (('Bz',case.bz),('J',case.j)):
        if key not in associations or result_path(associations[key],case.manifest,case.scope) != path:
            raise ValueError(f'Z associates a different {key} file: {case.manifest}')
    if bz.get('solution') != j.get('solution'):
        raise ValueError(f'J and Bz have different solutions: {case.manifest}')
    units = [f['metadata'].get('units') for f in fields.values()]
    if not units[0] or len(set(units)) != 1:
        raise ValueError(f'J/Z/Bz coordinate units differ: {case.manifest}')
