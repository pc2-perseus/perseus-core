from datetime import datetime, timezone

from perseus.state_machine.CurrentStateTableEntry import CurrentStateTableEntry
from perseus.state_machine.Event import Event
from perseus.state_machine.Path import Path
from perseus.state_machine.StateMachineStructureError import StateMachineStructureError


class StateMachine:
    """
    This class represents a state machine which can take events to allow transitions between states.

    :param path: The top-level path of the state machine
    :type path: Path
    """

    _path: Path
    _events: list[Event]

    def __init__(self, path: Path):
        if path.first_states_with_conditions()[0].condition is not None:
            raise StateMachineStructureError(
                f"first state {path.first_states_with_conditions()[0].state_id} must have condition None, "
                + f"{path.first_states_with_conditions()[0].condition} given"
            )
        self._path = path
        self._events = []

    @property
    def path(self) -> Path:
        """
        Returns the top-level path of the state machine

        :return: The top-level path of the state machine
        :rtype: Path
        """
        return self._path

    @property
    def events(self) -> list[Event]:
        """
        Returns the list of all fired events

        :return: The list of all fired events
        :rtype: list[Events]
        """
        return self._events

    def current_states(self, at_datetime: datetime | None = None) -> list[str]:
        """
        Returns the current states of the state machine

        :return: A list of all current states of the state machine
        :rtype: list[str]
        """
        # pylint: disable=R0912,R1702,C0201,C0206
        current_states_table: dict[str, CurrentStateTableEntry] = {}
        first_state_id: str = self._path.first_states_with_conditions()[0].state_id
        current_states_table[first_state_id] = CurrentStateTableEntry(
            first_state_id,
            self._path.next_possible_states_with_conditions(first_state_id),
            [],
        )  # add starting state to table

        transitions_add: list[CurrentStateTableEntry] = []
        transitions_remove: list[str] = []
        fork_wait_list_edit: list[tuple[str, str]] = []

        if at_datetime is None:
            at_datetime = datetime.now(tz=timezone.utc)

        for event in [
            e for e in self._events if datetime.fromisoformat(e.occurred) <= at_datetime
        ]:
            if event.state_overwrite is not None and len(event.state_overwrite) > 0:
                current_states_table = {}
                for state_id in event.state_overwrite:
                    current_states_table[state_id] = CurrentStateTableEntry(
                        state_id,
                        self._path.next_possible_states_with_conditions(state_id),
                        [],
                    )
            for state_id, entry in current_states_table.items():
                if event.state_id == state_id:
                    flag: bool = False
                    if (
                        event.value is not None
                    ):  # check if there is a transition with correct condition (if there is a value in the event)
                        for (
                            possible_transitions
                        ) in entry.next_possible_states_with_conditions:
                            if possible_transitions.condition is not None and [
                                i
                                for i in event.value
                                if i in possible_transitions.condition
                            ]:
                                flag = True
                                transitions_add.append(
                                    CurrentStateTableEntry(
                                        possible_transitions.state_id,
                                        self._path.next_possible_states_with_conditions(
                                            possible_transitions.state_id
                                        ),
                                        fork_wait_list=possible_transitions.fork_wait_list,
                                    )
                                )
                                transitions_remove.append(state_id)
                                fork_wait_list_edit.append(
                                    (possible_transitions.state_id, state_id)
                                )
                    if (
                        not flag
                    ):  # check if there is a possible transition without condition
                        for (
                            possible_transitions
                        ) in entry.next_possible_states_with_conditions:
                            if possible_transitions.condition is None:
                                transitions_add.append(
                                    CurrentStateTableEntry(
                                        possible_transitions.state_id,
                                        self._path.next_possible_states_with_conditions(
                                            possible_transitions.state_id
                                        ),
                                        fork_wait_list=possible_transitions.fork_wait_list,
                                    )
                                )
                                transitions_remove.append(state_id)
                                fork_wait_list_edit.append(
                                    (possible_transitions.state_id, state_id)
                                )
            for state_id in set(
                transitions_remove
            ):  # remove states that have been left
                current_states_table.pop(state_id)
            transitions_remove = []
            for entry in transitions_add:  # add states that have been entered
                if entry.current_state_id not in current_states_table.keys():
                    current_states_table[entry.current_state_id] = entry
            transitions_add = []

            for (
                state_id,
                entry,
            ) in current_states_table.items():  # handle changes in the fork wait lists
                for item in fork_wait_list_edit:
                    if item[1] in entry.fork_wait_list:
                        entry.fork_wait_list.remove(item[1])
                        if item[0] != state_id:
                            entry.fork_wait_list.append(item[0])

        return [
            state_item
            for state_item in current_states_table.keys()
            if len(current_states_table[state_item].fork_wait_list) == 0
        ]

    def add_event(self, event: Event):
        """
        Adds an event to the state machine

        :param event: The fired event
        :type event: Event
        """
        self._events.append(event)

    def to_mermaid(self) -> str:
        """
        Returns the state machine as a mermaid chart.

        :return: The mermaid chart
        :rtype: string
        """
        return (
            "stateDiagram-v2\nclassDef currentState fill:#826CC6\n"
            + f"{self._path.to_mermaid('[*]', '[*]', [], self.current_states())}"
        )
