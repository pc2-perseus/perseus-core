from json import JSONEncoder

from perseus.logger import development_logger, production_logger

from .StateMachine import StateMachine


class StateMachineJSONEncoder(JSONEncoder):
    """
    This class encodes a :class:`perseus.state_machine.StateMachine` into
        a JSON-formatted :class:`perseus.state_machine.StateMachine` when using json.dumps().
    """

    def default(self, o) -> dict:
        if isinstance(o, StateMachine):
            return {
                "path": o.path.dict_representation(),
                "events": [
                    (
                        event.state_id,
                        event.value,
                        event.comment,
                        event.by,
                        event.occurred,
                        event.state_overwrite,
                    )
                    for event in o.events
                ],
            }
        development_logger.error(
            "PERSEUS expected a state machine but got %s instead.", o
        )  # pragma: no cover
        production_logger.error(
            "PERSEUS expected a state machine but got %s instead.", o
        )  # pragma: no cover
        raise ValueError(
            f"Expected StateMachine, got {type(o)} instead"
        )  # pragma: no cover
