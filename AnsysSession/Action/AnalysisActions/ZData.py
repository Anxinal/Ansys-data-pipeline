"""Write readable metadata and masked surface-distance arrays atomically per file."""
import json
from pathlib import Path

import numpy as np


def save_z_record(folder, record, arrays):
    folder = Path(folder)
    folder.mkdir(parents=True,exist_ok=True)
    json_path, npz_path = folder/'z.json',folder/'z.npz'
    json_temp, npz_temp = folder/'z.json.tmp',folder/'z.npz.tmp'
    payload = {k:v for k,v in record.items() if k != 'field_files'}
    payload['field_files_json'] = json.dumps(record['field_files'])
    payload.update(arrays)
    try:
        json_temp.write_text(json.dumps(record,indent=2),encoding='utf-8')
        with npz_temp.open('wb') as stream:
            np.savez_compressed(stream,**payload)
        npz_temp.replace(npz_path)
        json_temp.replace(json_path)
    finally:
        json_temp.unlink(missing_ok=True)
        npz_temp.unlink(missing_ok=True)
    return json_path,npz_path
