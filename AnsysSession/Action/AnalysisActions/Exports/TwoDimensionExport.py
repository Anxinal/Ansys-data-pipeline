"""Generic 2D masks, array serialization and optional readable metadata."""
import json
from pathlib import Path
import numpy as np
from .BaseExport import Export


class TwoDimensionExport(Export):
    dimensions = 2

    @staticmethod
    def serialize(folder, name, arrays, record, include_json=False):
        arrays = {key:np.asarray(value) for key,value in arrays.items()}
        x,y,valid = (arrays[key] for key in ('x','y','valid'))
        if any(a.ndim != 1 or not len(a) or not np.isfinite(a).all() or np.any(np.diff(a) <= 0) for a in (x,y)):
            raise ValueError('2D export needs finite increasing X and Y axes')
        if valid.dtype != bool or valid.shape != (len(y),len(x)):
            raise ValueError('2D export needs a boolean mask matching its XY grid')
        for key,value in arrays.items():
            if key not in ('x','y'):
                if value.shape != valid.shape or value.dtype.kind not in 'biufc':
                    raise ValueError(f'Invalid 2D export array: {key}')
                if value.dtype.kind != 'b':
                    arrays[key] = np.where(valid & np.isfinite(value),value,np.nan)
        payload = {key+'_json' if isinstance(value,dict) else key:
                   json.dumps(value) if isinstance(value,dict) else value for key,value in record.items()}
        payload.update(arrays)
        if any(np.asarray(value).dtype.hasobject for value in payload.values()):
            raise ValueError('Export arrays and metadata must load without pickle')
        folder = Path(folder)
        folder.mkdir(parents=True,exist_ok=True)
        npz = folder/(name+'.npz')
        json_path = folder/(name+'.json') if include_json else None
        npz_temp = npz.with_suffix('.npz.tmp')
        json_temp = json_path.with_suffix('.json.tmp') if json_path else None
        try:
            if json_temp:
                json_temp.write_text(json.dumps(record,indent=2),encoding='utf-8')
            with npz_temp.open('wb') as stream:
                np.savez_compressed(stream,**payload)
            npz_temp.replace(npz)
            if json_temp:
                json_temp.replace(json_path)
        finally:
            npz_temp.unlink(missing_ok=True)
            if json_temp:
                json_temp.unlink(missing_ok=True)
        return json_path,npz
