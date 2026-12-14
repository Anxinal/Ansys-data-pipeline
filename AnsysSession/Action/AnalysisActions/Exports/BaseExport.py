"""Common action lifecycle for field and geometry exports."""
from abc import abstractmethod
from pathlib import Path
from configs import DEFAULT_OUTPUT_DIR
from ...Action import AnsysAction


class Export(AnsysAction):
    def __init__(self, session, board, output_dir=DEFAULT_OUTPUT_DIR, *, geometry=None, label='Export'):
        super().__init__(session,label)
        self.board, self.geometry = board,geometry
        self.output_dir = Path(output_dir).expanduser().resolve()

    @abstractmethod
    def produce(self): ...

    def act(self):
        self.result, self.error = None,None
        try:
            self.result = self.produce()
        except Exception as error:
            self.error = f'{type(error).__name__}: {error}'
            return self.FAILURE
        return self.SUCCESS
