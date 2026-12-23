"""Generate Bz, voxel |J|, and Z for the configured design and to_test.txt."""
from pathlib import Path
from AnsysSession.AllFieldsSettings import prepare
from AnsysSession.AllFieldsRunner import run


def main():
    options, output = prepare(Path(__file__).resolve().parent)
    from AnsysSession.Action.AnalysisActions.AllFields3DProcedure import AllFields3DProcedure
    return run(options,output,procedure=AllFields3DProcedure,z_step=options.DEFAULT_Z_STEP)


if __name__ == '__main__':
    raise SystemExit(0 if main()['status'] == 'success' else 1)
