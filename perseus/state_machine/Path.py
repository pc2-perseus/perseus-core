from uuid import uuid4

from perseus.logger import development_logger
from perseus.state_machine.PathElement import PathElement
from perseus.state_machine.StateCondition import StateCondition
from perseus.state_machine.StateMachineStructureError import StateMachineStructureError


class Path:
    """
    This class represents a path inside a :class:`perseus.state_machine.StateMachine`.

    :param items: The different states or :class:`perseus.state_machine.PathElement` objects inside the path
            and the corresponding condition(s)
    :type items: tuple[str | PathElement, list[str] | None]
    """

    _items: tuple[tuple[str | PathElement, list[str] | None], ...]

    def __init__(self, *items: tuple[str | PathElement, list[str] | None]):
        """
        Constructor method
        """
        if len(items) == 0:
            raise StateMachineStructureError("cannot create a path without any states")
        if isinstance(items[0][0], PathElement):
            raise StateMachineStructureError(
                "cannot create a path where the first element is not a state"
            )
        for index, item in enumerate(items):
            if isinstance(item[0], PathElement) and item[1] is not None:
                raise StateMachineStructureError(
                    "cannot add a condition to choices and forks"
                )
            if (
                isinstance(item[0], PathElement)
                and index + 1 < len(items)
                and isinstance(items[index + 1][0], PathElement)
            ):
                raise StateMachineStructureError(
                    "cannot connect forks and choices without a state in between"
                )
        self._items = items

    def dict_representation(self) -> dict:
        """
        Creates a dictionary representation of the path

        :return: a dictionary representation of the path
        :rtype: dict
        """
        data: dict = {"type": "Path", "items": []}
        for item in self._items:
            if isinstance(item[0], PathElement):
                data["items"].append(
                    {"element": item[0].dict_representation(), "condition": item[1]}
                )
            else:
                data["items"].append({"element": item[0], "condition": item[1]})
        return data

    def has_state(self, state_id: str) -> bool:
        """
        Checks if the path holds the given state

        :param state_id: The id of the state
        :type state_id: str
        :return: If the path holds the given state
        :rtype: bool
        """
        flag: bool = False
        for item in self._items:
            if (
                isinstance(item[0], PathElement) and item[0].has_state(state_id)
            ) or item[0] == state_id:
                flag = True
        return flag

    def first_states_with_conditions(self) -> list[StateCondition]:
        """
        Returns the beginning states of a path, including their conditions

        :return: The beginning states of a path, including their conditions
        :rtype: list[StateCondition]
        """
        if isinstance(self._items[0][0], PathElement):
            development_logger.warning(
                "PERSEUS detected a state machine object containing an item in front of a path that is no state. "
                + "This can cause unexpected behaviour."
            )  # pragma: no cover
            return self._items[0][0].first_states_with_conditions()  # pragma: no cover
        return [StateCondition(self._items[0][0], self._items[0][1])]

    @staticmethod
    def __remove_duplicate_states(
        duplicate_list: list[StateCondition],
    ) -> list[StateCondition]:
        working_dict: dict[str, tuple[list[str], list[str], bool]] = {}
        for item in duplicate_list:
            if item.state_id not in working_dict:
                working_dict[item.state_id] = ([], [], item.entering_fork)
            if item.condition is not None:
                working_dict[item.state_id][0].extend(item.condition)
            if len(item.fork_wait_list) > 0:
                working_dict[item.state_id][1].extend(item.fork_wait_list)
        final_list: list[StateCondition] = []
        for state_id, value in working_dict.items():
            if (
                len(value[0]) > 0 and len(value[1]) > 0
            ):  # this case should not be able to occur
                development_logger.warning(
                    "PERSEUS detected a state machine object containing a fork with a condition "
                    + "(%s -> %s). This can cause unexpected behaviour.",
                    state_id,
                    value[0],
                )  # pragma: no cover
                final_list.append(
                    StateCondition(
                        state_id,
                        condition=value[0],
                        fork_wait_list=value[1],
                        entering_fork=value[2],
                    )
                )  # pragma: no cover
            elif len(value[0]) > 0:
                final_list.append(
                    StateCondition(state_id, condition=value[0], entering_fork=value[2])
                )
            elif len(value[1]) > 0:
                final_list.append(
                    StateCondition(
                        state_id, fork_wait_list=value[1], entering_fork=value[2]
                    )
                )
            else:
                final_list.append(StateCondition(state_id, entering_fork=value[2]))
        return final_list

    def __next_possible_states_helper(self, index: int) -> list[StateCondition]:
        possible_states: list[StateCondition] = []
        if isinstance(self._items[index][0], PathElement):
            first_states: list[StateCondition] = self._items[index][
                0
            ].first_states_with_conditions()  # if next path item is a choice or fork, select first states inside
            for state_condition in first_states:
                if state_condition.entering_fork and (index + 1) < len(
                    self._items
                ):  # handle entry point of a fork
                    states_after_fork: list[StateCondition] = []
                    if isinstance(
                        self._items[index + 1][0], PathElement
                    ):  # this case should not be able to occur
                        development_logger.warning(
                            "PERSEUS detected a state machine object containing a fork that ends not in a state. "
                            + "This can cause unexpected behaviour."
                        )  # pragma: no cover
                        states_after_fork.extend(
                            self._items[index + 1][0].first_states_with_conditions()
                        )  # pragma: no cover
                    else:
                        states_after_fork.append(
                            StateCondition(
                                self._items[index + 1][0], self._items[index + 1][1]
                            )
                        )
                    for states_after_fork_condition in states_after_fork:
                        possible_states.append(
                            StateCondition(
                                states_after_fork_condition.state_id,
                                fork_wait_list=[state_condition.state_id],
                            )
                        )
                    state_condition.entering_fork = False
            possible_states.extend(first_states)
        else:
            possible_states.append(
                StateCondition(self._items[index][0], self._items[index][1])
            )
        return possible_states

    def next_possible_states_with_conditions(
        self, state_id: str
    ) -> list[StateCondition]:
        """
        Returns the possible transitions for a specific state

        :param state_id: The id of the current state
        :type state_id: str
        :return: The possible transitions for a specific state
        :rtype: list[StateCondition]
        """
        # pylint: disable=R1702
        possible_states: list[StateCondition] = []
        for index, item in enumerate(self._items):
            if isinstance(item[0], PathElement):
                list_to_add: list[StateCondition] = item[
                    0
                ].next_possible_states_with_conditions(
                    state_id
                )  # search for state occurrences and add possible transitions
                if len(list_to_add) > 0:  # add possible transitions if there are any
                    for state_condition in list_to_add:
                        if state_condition.entering_fork and (index + 1) < len(
                            self._items
                        ):  # handle entry point of a fork
                            states_after_fork: list[StateCondition] = []
                            if isinstance(
                                self._items[index + 1][0], PathElement
                            ):  # this case should not be able to occur
                                development_logger.warning(
                                    "PERSEUS detected a state machine object containing a fork that ends not in a "
                                    + "state. This can cause unexpected behaviour."
                                )  # pragma: no cover
                                states_after_fork.extend(
                                    self._items[index + 1][
                                        0
                                    ].first_states_with_conditions()
                                )  # pragma: no cover
                            else:
                                states_after_fork.append(
                                    StateCondition(
                                        self._items[index + 1][0],
                                        self._items[index + 1][1],
                                    )
                                )
                            for states_after_fork_condition in states_after_fork:
                                possible_states.append(
                                    StateCondition(
                                        states_after_fork_condition.state_id,
                                        fork_wait_list=[state_condition.state_id],
                                    )
                                )
                            state_condition.entering_fork = False
                    possible_states.extend(list_to_add)
                elif (
                    item[0].has_state(state_id)
                    and state_id not in [s[0] for s in self._items]
                    and (index + 1) < len(self._items)
                ):  # assume all possible transitions are interconnecting multiple path items
                    possible_states.extend(
                        self.__next_possible_states_helper(index + 1)
                    )
            elif item[0] == state_id and (index + 1) < len(self._items):
                possible_states.extend(self.__next_possible_states_helper(index + 1))
        return self.__remove_duplicate_states(possible_states)

    def to_mermaid(
        self,
        start: str,
        end: str,
        already_done: list[str],
        current_states: list[str],
        end_conditions: list[str] | None = None,
    ) -> str:
        # pylint: disable=C0116,C0200,W0212,R0912,R0913,R0917,R1702
        path_chart = ""
        previous = [start]
        for i in range(len(self._items)):
            item = self._items[i]
            if isinstance(item[0], PathElement):
                if type(item[0]).__name__ == "Choice":
                    state_name = str(uuid4()).replace("-", "_")
                    path_chart += f"state {state_name} <<choice>>\n"
                    for previous_item in previous:
                        path_chart += f"{previous_item} --> {state_name}\n"

                    for path in item[0]._paths:
                        if len(self._items) > i + 1:
                            if isinstance(self._items[i + 1][0], PathElement):
                                pass
                            else:
                                path_chart += path.to_mermaid(
                                    state_name,
                                    self._items[i + 1][0],
                                    already_done,
                                    current_states,
                                    self._items[i + 1][1],
                                )
                        else:
                            path_chart += path.to_mermaid(
                                state_name,
                                end,
                                already_done,
                                current_states,
                                end_conditions,
                            )
                elif type(item[0]).__name__ == "Fork":
                    fork_name = str(uuid4()).replace("-", "_")
                    join_name = str(uuid4()).replace("-", "_")
                    path_chart += f"state {fork_name} <<fork>>\n"
                    path_chart += f"state {join_name} <<join>>\n"

                    for previous_item in previous:
                        path_chart += f"{previous_item} --> {fork_name}\n"

                    for path in item[0].paths:
                        path_chart += path.to_mermaid(
                            fork_name, join_name, already_done, current_states
                        )
                    if len(self._items) > i + 1:
                        if isinstance(self._items[i + 1][0], PathElement):
                            pass
                        else:
                            path_chart += f"{join_name} --> {self._items[i + 1][0]}{":::currentState" if self._items[i + 1][0] in current_states else ""}\n"
                    else:
                        path_chart += f"{join_name} --> {end}{":::currentState" if end in current_states else ""}\n"

                previous = []
            else:
                if len(path_chart) == 0:
                    path_chart += (
                        f"{start} --> {item[0]}{":::currentState" if item[0] in current_states else ""}:"
                        + f" {"" if item[1] is None else ", ".join(item[1])}\n"
                    )
                else:
                    for previous_item in previous:
                        path_chart += (
                            f"{previous_item} --> {item[0]}"
                            + f"{":::currentState" if item[0] in current_states else ""}: "
                            + f"{"" if item[1] is None else ", ".join(item[1])}\n"
                        )
                if item[0] not in already_done:
                    previous = [item[0]]
                already_done.append(item[0])

        if len(previous) > 0:
            for previous_item in previous:
                if self.has_state(previous_item):
                    path_chart += f"{previous_item} --> {end}{":::currentState" if end in current_states else ""}\n"

        return path_chart
