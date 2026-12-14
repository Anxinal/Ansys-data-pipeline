"""Shared filenames, stale-output cleanup, and native field-file validation."""
from ....utils import file_stem


def field_path(session, directory, setup, quantity):
    stem = '_'.join(file_stem(v) for v in (session.project_name,session.design,setup,quantity))
    return directory / (stem+'.fld')


def export_field(session, path, expression, grid, solution):
    export_native(path, lambda:session.export_field_on_grid(expression,path,*grid,solution))


def export_native(path, write):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.unlink(missing_ok=True)
    path.with_suffix('.npz').unlink(missing_ok=True)
    write()
    if not path.is_file() or not path.stat().st_size:
        raise RuntimeError(f'AEDT did not write the field export {path}')
