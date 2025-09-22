from perseus.state_machine.Path import Path
from perseus.state_machine.PathElement import PathElement
from perseus.state_machine.StateCondition import StateCondition
from perseus.state_machine.StateMachineStructureError import StateMachineStructureError


class Choice(PathElement):
    """
    This class represents a choice element in a :class:`perseus.state_machine.StateMachine`.

    :param paths: The paths connected to the choice element
    :type paths: tuple[Path, ...]
    """

    _paths: tuple[Path, ...]

    def __init__(self, *paths: Path):
        """
        Constructor method
        """
        if len(paths) == 0:
            raise StateMachineStructureError("cannot create a choice without any paths")
        conditions: list[str | None] = []
        for path in paths:
            for state in path.first_states_with_conditions():
                if state.condition in conditions or (
                    state.condition is not None
                    and any(i in state.condition for i in conditions)
                ):
                    raise StateMachineStructureError(
                        "cannot add to paths with same conditions to a choice element"
                    )
                if state.condition is None:
                    conditions.append(state.condition)
                else:
                    conditions.extend(state.condition)

        self._paths = paths

    @property
    def paths(self) -> tuple[Path, ...]:  # pragma: no cover
        # pylint: disable=C0116
        return self._paths

    def has_state(self, state_id: str) -> bool:
        flag: bool = False
        for path in self._paths:
            if path.has_state(state_id):
                flag = True
        return flag

    def first_states_with_conditions(self) -> list[StateCondition]:
        states_with_conditions: list[StateCondition] = []
        for path in self._paths:
            states_with_conditions.extend(path.first_states_with_conditions())
        return states_with_conditions

    def next_possible_states_with_conditions(
        self, state_id: str
    ) -> list[StateCondition]:
        possible_states: list[StateCondition] = []
        for path in self._paths:
            possible_states.extend(path.next_possible_states_with_conditions(state_id))
        return possible_states

    def dict_representation(self) -> dict:
        data: dict = {
            "type": "Choice",
            "paths": [path.dict_representation() for path in self._paths],
        }
        return data
