"""Refresh this saved case's Z map from the configured CAD object, without solving."""
import json
import os
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import configs

ROOT = Path(__file__).resolve().parent
CASE_DIR = ROOT / 'Result/ZTest_20261113_142832/cases/case_1_VCC317_GND376'
TEMP = ROOT / 'Result/ZSurfaceCheck/temp'
TEMP.mkdir(parents=True, exist_ok=True)
os.environ.update(TEMP=str(TEMP), TMP=str(TEMP), PYAEDT_USE_PRE_GRPC_ARGS='True')
from ansys.aedt.core import settings
from AnsysSession.ConfiguredSession import open_configured
from AnsysSession.Action.AnalysisActions.SampleConductorSurface import SampleConductorSurface
from AnsysSession.Action.AnalysisActions.ZData import save_z_record
from AnsysSession.Action.AnalysisActions.ZFields import field_grid
def main():
    case = json.loads((CASE_DIR / 'result.json').read_text())
    record = json.loads(Path(case['z json file']).read_text())
    if (record['project'],record['design']) != (Path(configs.DEFAULT_INPUT_PATH).stem,configs.DESIGN):
        raise ValueError('Saved case does not belong to the configured project/design')
    fields = [SimpleNamespace(result={**case[q]}) for q in ('Bz','J') if q in case]
    _, x, y = field_grid(fields)
    settings.release_on_exception = False
    settings.enable_global_log_file = settings.enable_local_log_file = False
    desktop, session = open_configured(configs, TEMP.parent)
    try:
        before = session.model_objects(), [session.variable_value(v) for v in configs.PIN_COUNT_VARIABLES.values()]
        expected = record['conductor_z_min'],record['conductor_z_max']
        if session.units != record['units'] or not np.allclose(session.z_bounds(record['board']),expected):
            raise ValueError('Saved case geometry bounds or units differ from the configured object')
        board, geometry = SimpleNamespace(name=record['board']),SimpleNamespace(probe_z=record['probe_z'])
        folder = Path(case['z json file']).parent
        summary, arrays = SampleConductorSurface(session,board,geometry,x,y,folder).run()
        if before != (session.model_objects(),[session.variable_value(v) for v in configs.PIN_COUNT_VARIABLES.values()]):
            raise RuntimeError('Model participation or pin variables changed during the read-only surface export')
        # Preserve the saved excitation labels: the board mesh is independent of pin positions.
        record.update(summary)
        save_z_record(folder,record,arrays)
        case.update(summary)
        (CASE_DIR / 'result.json').write_text(json.dumps(case,indent=2),encoding='utf-8')
        print(json.dumps(summary,indent=2),flush=True)
    finally:
        desktop.release_desktop(close_projects=False,close_on_exit=False)
if __name__ == '__main__':
    main()
