from dataclasses import dataclass, field


@dataclass
class StateCondition:
    """
    This class holds information about the required conditions for a possible transition to a state.

    :param state_id: The id of the state
    :type state_id: str
    :param condition: A list of values an event needs to hold to trigger a transition to this state
    :type condition: list[str] | None
    :param entering_fork: Indicates if a transition to this state enters a fork
    :type entering_fork: bool
    :param fork_wait_list: If the current state is not yet active because it waits for a fork to complete,
        this list holds all states that need to complete beforehand
    :type fork_wait_list: list[str]
    """

    state_id: str
    condition: list[str] | None = None
    entering_fork: bool = False
    fork_wait_list: list[str] = field(default_factory=list[str])
