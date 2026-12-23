"""Geometry-derived Z maps sharing the common 2D export serialization."""
from configs import PIN_COUNT_VARIABLES
from ....utils import file_stem
from .TwoDimensionExport import TwoDimensionExport
from ..ZFields import field_grid
from ..SampleConductorSurface import SampleConductorSurface


class ZExport(TwoDimensionExport):
    def __init__(self, session, board, geometry, output_dir, case_id, field_exports, *, samples=None, surface_cache=None, xy_grid=None):
        super().__init__(session,board,output_dir,geometry=geometry,label='Export_Z')
        self.case_id, self.field_exports = case_id,list(field_exports)
        self.samples = samples
        self.surface_cache = surface_cache
        self.xy_grid = xy_grid

    def produce(self):
        session = self.session
        fields,x,y = field_grid(self.field_exports, self.xy_grid)
        folder = self.output_dir
        for name in (session.project_name,session.design,self.board.name,self.case_id):
            folder /= file_stem(name)
        shared = self.samples or next((getattr(field,'samples',None) for field in self.field_exports
                                      if getattr(field,'samples',None) is not None),None)
        if shared is not None:
            import numpy as np
            data = shared.result
            if data is None or any(axis.shape != data.arrays[name].shape or
                    not np.allclose(axis,data.arrays[name],rtol=0,atol=1e-8) for name,axis in (('x',x),('y',y))):
                raise ValueError('Shared surface sampling grid differs from field export')
            summary,arrays = data.metadata,{**data.arrays,'x':x,'y':y}
        else:
            summary,arrays = SampleConductorSurface(session,self.board,self.geometry,x,y,folder,cache=self.surface_cache).run()
        geometry = self.geometry.surface_metadata() if shared is not None else self.geometry.metadata()
        record = {**geometry,'project':session.project_name,'design':session.design,
                  'board':self.board.name,'case_id':self.case_id,'field_files':fields,**summary}
        record.update({f'{label}_pin':str(session.variable_value(var)) for label,var in PIN_COUNT_VARIABLES.items()})
        json_path,npz_path = self.serialize(folder,'z',arrays,record,include_json=True)
        return {'z json file':str(json_path),'z npz file':str(npz_path),
                **geometry,**summary}
