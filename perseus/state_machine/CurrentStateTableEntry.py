from dataclasses import dataclass

from perseus.state_machine.StateCondition import StateCondition


@dataclass
class CurrentStateTableEntry:
    """
    This class holds an entry in the table of current states for a :class:`perseus.state_machine.StateMachine` instance.

    :param current_state_id: The id of the current state
    :type current_state_id: str
    :param next_possible_states_with_conditions: The list of possible transitions
    :type next_possible_states_with_conditions: list[StateCondition]
    :param fork_wait_list: If the current state is not yet active because it waits for a fork to complete,
        this list holds all states that need to complete beforehand
    :type fork_wait_list: list[str]
    """

    current_state_id: str
    next_possible_states_with_conditions: list[StateCondition]
    fork_wait_list: list[str]
