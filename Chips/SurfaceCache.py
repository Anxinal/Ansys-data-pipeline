"""Run-local geometry cache; current-density and magnetic-field values are never cached."""
import numpy as np


class SurfaceCache:
    def __init__(self):
        self.meshes,self.samples = {},{}

    @staticmethod
    def mesh_key(board,geometry):
        return board.name,tuple(board.bounding_box),geometry.units

    def key(self,board,geometry,x,y,kind,offset=None):
        axes = tuple((a.shape,a.tobytes()) for a in (np.asarray(x,dtype=np.float64),
                                                    np.asarray(y,dtype=np.float64)))
        return self.mesh_key(board,geometry),geometry.probe_z,axes,kind,offset

    def mesh(self,board,geometry,load):
        key = self.mesh_key(board,geometry)
        if key not in self.meshes:
            self.meshes[key] = load()
        return self.meshes[key]
