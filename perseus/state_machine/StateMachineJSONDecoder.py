# pylint: disable=E0202
from json import JSONDecoder

from perseus.state_machine.Choice import Choice
from perseus.state_machine.Event import Event
from perseus.state_machine.Fork import Fork
from perseus.state_machine.Path import Path
from perseus.state_machine.PathElement import PathElement
from perseus.state_machine.StateMachine import StateMachine


class StateMachineJSONDecoder(JSONDecoder):
    """
    This class decodes a JSON-formatted :class:`perseus.state_machine.StateMachine` into
        a :class:`perseus.state_machine.StateMachine` when using json.loads().
    """

    def __init__(self, *args, **kwargs):
        super().__init__(object_hook=self.object_hook, *args, **kwargs)

    def object_hook(self, dictionary):
        # pylint: disable=C0116
        def create_path(data: dict) -> Path:  # used to recursively re-create a path
            items: list[tuple[str | PathElement, list[str] | None]] = []
            for item in data["items"]:
                if isinstance(item["element"], str):
                    items.append((item["element"], item["condition"]))
                elif item["element"]["type"] == "Fork":
                    items.append(
                        (
                            Fork(
                                *[
                                    create_path(path)
                                    for path in item["element"]["paths"]
                                ]
                            ),
                            item["condition"],
                        )
                    )
                elif item["element"]["type"] == "Choice":
                    items.append(
                        (
                            Choice(
                                *[
                                    create_path(path)
                                    for path in item["element"]["paths"]
                                ]
                            ),
                            item["condition"],
                        )
                    )
            return Path(*items)

        if set(dictionary.keys()) == {
            "events",
            "path",
        }:  # verify if JSON holds necessary data
            s: StateMachine = StateMachine(create_path(dictionary["path"]))
            for event in dictionary["events"]:
                s.add_event(
                    Event(event[0], event[1], event[2], event[3], event[4], event[5])
                )
            return s
        return dictionary
