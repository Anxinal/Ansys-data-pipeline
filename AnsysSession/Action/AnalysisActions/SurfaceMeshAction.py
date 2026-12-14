"""Shared named-board mesh acquisition and optional run-local sample reuse."""
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from ..Action import AnsysAction


class SurfaceMeshAction(AnsysAction):
    def __init__(self,session,board,geometry,folder,label,cache=None):
        super().__init__(session,label)
        self.board,self.geometry,self.folder = board,geometry,Path(folder)
        self.cache = cache

    def mesh(self):
        def load():
            self.folder.mkdir(parents=True,exist_ok=True)
            with TemporaryDirectory(prefix='surface_',dir=self.folder) as temporary:
                triangles = np.asarray(self.session.surface_triangles(self.board.name,temporary),dtype=float)
            triangles.setflags(write=False)
            return triangles
        return self.cache.mesh(self.board,self.geometry,load) if self.cache is not None else load()

    def sample_key(self,x,y,kind,offset=None):
        return self.cache.key(self.board,self.geometry,x,y,kind,offset) if self.cache is not None else None

    def cached(self,key):
        return self.cache.samples.get(key) if self.cache is not None else None

    def remember(self,key):
        if self.cache is not None:
            self.cache.samples[key] = self.result
