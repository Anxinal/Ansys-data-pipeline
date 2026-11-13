"""Export z-distance labels separately from the field arrays."""
from pathlib import Path

from configs import PIN_COUNT_VARIABLES
from ...utils import file_stem
from ..Action import AnsysAction
from .ZData import save_z_record


class ZExport(AnsysAction):
    def __init__(self, session, board, geometry, output_dir, case_id, field_exports):
        super().__init__(session,'Export_Z')
        self.board, self.geometry = board, geometry
        self.output_dir, self.case_id = Path(output_dir),case_id
        self.field_exports = list(field_exports)

    def act(self):
        session, fields = self.session, {}
        for export in self.field_exports:
            result = export.result or {}
            path = Path(result.get('npz file',''))
            if not path.is_file():
                self.error = f'Cannot associate Z label with missing field export: {path}'
                return self.FAILURE
            quantity = 'J' if result.get('quantity') == '|J|' else 'Bz'
            fields[quantity] = str(path.resolve())
        record = {**self.geometry.metadata(),'project':session.project_name,'design':session.design,
                  'board':self.board.name,'case_id':self.case_id,'field_files':fields}
        record.update({f'{label}_pin':str(session.variable_value(var)) for label,var in PIN_COUNT_VARIABLES.items()})
        folder = self.output_dir
        for name in (session.project_name,session.design,self.board.name,self.case_id):
            folder /= file_stem(name)
        json_path,npz_path = save_z_record(folder,record)
        self.result = {'z json file':str(json_path),'z npz file':str(npz_path),
                       **self.geometry.metadata()}
        return self.SUCCESS
