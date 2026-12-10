from Chips.Components import Component
from Chips.Positions import Position

from ..ModelEditor import AedtError
from .Action import AnsysAction


class RootSelect(AnsysAction):
    """Select the root component of the current design app and only set them active."""

    def __init__(self, app, component: Component, to_position: Position):
        super().__init__(app, "Move Component")
        self.component = component
        self.to_position = to_position

    def act(self) -> int:
        """Move a component within the current design app"""
       
