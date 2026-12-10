"""Export z-distance labels separately from the field arrays."""
from pathlib import Path

from configs import PIN_COUNT_VARIABLES
from ...utils import file_stem
from ..Action import AnsysAction
from .ZData import save_z_record
from .ZFields import field_grid
from .SampleConductorSurface import SampleConductorSurface


class ZExport(AnsysAction):
    def __init__(self, session, board, geometry, output_dir, case_id, field_exports):
        super().__init__(session,'Export_Z')
        self.board, self.geometry = board, geometry
        self.output_dir, self.case_id = Path(output_dir),case_id
        self.field_exports = list(field_exports)

    def act(self):
        session = self.session
        try:
            fields, x, y = field_grid(self.field_exports)
        except (ValueError, KeyError, OSError) as error:
            self.error = str(error)
            return self.FAILURE
        folder = self.output_dir
        for name in (session.project_name,session.design,self.board.name,self.case_id):
            folder /= file_stem(name)
        summary, arrays = SampleConductorSurface(session,self.board,self.geometry,x,y,folder).run()
        record = {**self.geometry.metadata(),'project':session.project_name,'design':session.design,
                  'board':self.board.name,'case_id':self.case_id,'field_files':fields,**summary}
        record.update({f'{label}_pin':str(session.variable_value(var)) for label,var in PIN_COUNT_VARIABLES.items()})
        json_path,npz_path = save_z_record(folder,record,arrays)
        self.result = {'z json file':str(json_path),'z npz file':str(npz_path),
                       **self.geometry.metadata(),**summary}
        return self.SUCCESS
