from abc import ABC, abstractmethod

from perseus.state_machine.StateCondition import StateCondition


class PathElement(ABC):
    """
    Abstract base class for :class:`perseus.state_machine.Choice` and :class:`perseus.state_machine.Fork`.
    """

    @abstractmethod
    def first_states_with_conditions(self) -> list[StateCondition]:
        """
        Returns the beginning states of an element, including their conditions

        :return: The beginning states of an element, including their conditions
        :rtype: list[StateCondition]
        """

    @abstractmethod
    def has_state(self, state_id: str) -> bool:
        """
        Checks if the element holds the given state

        :param state_id: The id of the state
        :type state_id: str
        :return: If the element holds the given state
        :rtype: bool
        """

    @abstractmethod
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

    @abstractmethod
    def dict_representation(self) -> dict:
        """
        Creates a dictionary representation of the element

        :return: a dictionary representation of the element
        :rtype: dict
        """
