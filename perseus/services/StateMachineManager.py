import re
import inspect
from typing import Any
from copy import deepcopy

from perseus.security import CoreRoleName
from perseus.datamanager import DatabaseManager, StoredStateMachine
from perseus.state_machine import *

from .BaseService import BaseService
import perseus.states.custom
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationParameter,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)


class StateMachineManager(BaseService):
    @classmethod
    def initialize(cls):
        StateMachineManager.add_permission(CoreRoleName.OWNER)
        StateMachineManager.add_frontend_menu_item(
            "State Machine Manager", "AccountTree"
        )

        # GET /service/StateMachineManager/states
        get_states_doc = EndpointDocumentation("states", "Get list of available states")
        get_states_doc.add_response(
            200,
            "Available states were retrieved successfully",
            [
                EndpointDocumentationProperty(
                    "states",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items", EndpointDocumentationPropertyType.STRING
                    ),
                ),
            ],
            {
                "states": ["InitialState", "ComputeProjectRunning", "Archive"],
            },
        )
        StateMachineManager.add_get_documentation(get_states_doc)

        # GET /service/StateMachineManager/state-machines
        get_sms_doc = EndpointDocumentation(
            "state-machines", "Get all stored state machines"
        )
        get_sms_doc.add_response(
            200,
            "Stored state machines were retrieved successfully",
            [
                EndpointDocumentationProperty(
                    "state_machines",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=StoredStateMachine.openapi_documentation_property(
                        property_name="items"
                    ),
                ),
            ],
            {
                "state_machines": [
                    {
                        "_id": "68b15a9a40270bcb2d90e0ca",
                        "state_machine_id": "default",
                        "state_machine": {
                            "current_states": ["InitialState"],
                            "events": [],
                            "graph": "graph TD; ...",
                        },
                    }
                ],
            },
        )
        StateMachineManager.add_get_documentation(get_sms_doc)

        # POST /service/StateMachineManager/test
        post_test_doc = EndpointDocumentation(
            "test",
            "Validate a Mermaid state machine graph and return its normalized graph",
        )
        post_test_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "state_machine_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "state_machine_graph", EndpointDocumentationPropertyType.STRING
                ),
            ],
        )
        post_test_doc.add_response(
            200,
            "State machine graph was validated successfully",
            [
                EndpointDocumentationProperty(
                    "graph",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                )
            ],
            {"graph": "graph TD; ..."},
        )
        StateMachineManager.add_post_documentation(post_test_doc)

        # POST /service/StateMachineManager/update
        post_update_doc = EndpointDocumentation(
            "update", "Update an existing stored state machine"
        )
        post_update_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "state_machine_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "state_machine_graph", EndpointDocumentationPropertyType.STRING
                ),
            ],
        )
        post_update_doc.add_response(
            200,
            "Stored state machine was updated successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )
        StateMachineManager.add_post_documentation(post_update_doc)

        # POST /service/StateMachineManager/create
        post_create_doc = EndpointDocumentation(
            "create", "Create a new stored state machine"
        )
        post_create_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "state_machine_id", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "state_machine_graph", EndpointDocumentationPropertyType.STRING
                ),
            ],
        )
        post_create_doc.add_response(
            200,
            "Stored state machine was created successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )
        StateMachineManager.add_post_documentation(post_create_doc)

        # DELETE /service/StateMachineManager/{state_machine_id}
        delete_doc = EndpointDocumentation(
            "{state_machine_id}", "Delete a stored state machine"
        )
        delete_doc.add_parameter(
            EndpointDocumentationParameter(
                name="state_machine_id",
                description="The id of the stored state machine to delete",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
            )
        )
        delete_doc.add_response(
            200,
            "Stored state machine was deleted successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )
        StateMachineManager.add_delete_documentation(delete_doc)

        db_manager = DatabaseManager()
        default = db_manager.get_item(
            StoredStateMachine, search_filter={"state_machine_id": "default"}
        )
        if default is None:
            db_manager.add_item(
                StoredStateMachine(
                    state_machine_id="default",
                    state_machine=StateMachine(
                        Path(
                            ("InitialState", None),
                            ("ComputeProjectRunning", None),
                            ("Archive", None),
                        )
                    ),
                )
            )

    @classmethod
    def from_mermaid(cls, mermaid: str) -> StateMachine | None:
        """
        Creates a state machine from a mermaid graph.

        :param mermaid: The mermaid graph
        :type mermaid: str
        :return: The state machine
        :rtype: string
        """
        mermaid = mermaid.replace(":::currentState", "")
        transitions = {}
        node_types = {}

        for line in mermaid.splitlines():
            line = line.strip()
            if line.startswith("classDef"):
                continue
            line = line.replace("$", "")

            match_node = re.match(r"state\s+(\w+)\s+<<(\w+)>>", line)
            if match_node:
                node_id, node_type = match_node.groups()
                node_types[node_id] = node_type.lower()  # "choice", "fork", "join"
                continue

            match_trans = re.match(r"(\w+)\s*-->\s*(\w+)(?::\s*(.*))?", line)
            if match_trans:
                src, dst, cond = match_trans.groups()
                cond = (
                    None
                    if cond is None
                    or cond.strip() == "default"
                    or len(cond.strip()) == 0
                    else [c.strip() for c in cond.split(",")]
                )
                if src not in transitions:
                    transitions[src] = []
                transitions[src].append((src, dst, cond))

        def reverse_transitions(
            state: str,
            valid_transitions: dict[str, list[tuple[str, str, None | list[str]]]],
        ) -> list[tuple[str, str, None | list[str]]]:
            rev = []
            for potential_rev, potential_transitions in valid_transitions.items():
                if potential_rev != state:
                    for potential_transition in potential_transitions:
                        if potential_transition[1] == state:
                            rev.append(
                                (
                                    potential_transition[0],
                                    potential_transition[1],
                                    potential_transition[2],
                                )
                            )
            return rev

        def build_choice(
            start: str,
            valid_transitions: dict[str, list[tuple[str, str, None | list[str]]]],
        ) -> (Choice, str | None):
            paths = []
            join = None
            for transition in valid_transitions[start][:]:
                index = len(paths)
                paths.append([])
                previous_item = start
                next_item = transition[1]
                next_value = transition[2]
                while next_item not in node_types:
                    paths[index].append((next_item, next_value))
                    valid_transitions[previous_item].remove(
                        (previous_item, next_item, next_value)
                    )
                    if (
                        next_item not in valid_transitions
                        or len(valid_transitions[next_item]) == 0
                    ):
                        break

                    previous_item = next_item
                    next_item = valid_transitions[previous_item][0][1]
                    next_value = valid_transitions[previous_item][0][2]

                    if (previous_item, next_item, next_value) not in valid_transitions[
                        previous_item
                    ]:
                        break
                if next_item in node_types:
                    valid_transitions[previous_item].remove(
                        (previous_item, next_item, next_value)
                    )
                    if node_types[next_item] == "choice":
                        choice_elements = build_choice(next_item, valid_transitions)
                        paths[index].append((choice_elements[0], None))
                        join = choice_elements[1]
                    elif node_types[next_item] == "fork":
                        fork_elements = build_fork(next_item, valid_transitions)
                        paths[index].append((fork_elements[0], None))
                        inner_path_elements = build_inner_path(
                            fork_elements[1], valid_transitions
                        )
                        paths[index].extend(inner_path_elements[0])
                    elif node_types[next_item] == "join":
                        join = next_item

            return Choice(*[Path(*path_items) for path_items in paths]), join

        def build_fork(
            start: str,
            valid_transitions: dict[str, list[tuple[str, str, None | list[str]]]],
        ) -> (Fork, str | None):
            join = None
            paths = []
            for transition in valid_transitions[start][:]:
                index = len(paths)
                paths.append([])
                previous_item = start
                next_item = transition[1]
                next_value = transition[2]
                while next_item not in node_types:
                    paths[index].append((next_item, next_value))
                    valid_transitions[previous_item].remove(
                        (previous_item, next_item, next_value)
                    )
                    if (
                        next_item not in valid_transitions
                        or len(valid_transitions[next_item]) == 0
                    ):
                        break

                    previous_item = next_item
                    next_item = valid_transitions[previous_item][0][1]
                    next_value = valid_transitions[previous_item][0][2]

                    if (previous_item, next_item, next_value) not in valid_transitions[
                        previous_item
                    ]:
                        break
                if next_item in node_types:
                    valid_transitions[previous_item].remove(
                        (previous_item, next_item, next_value)
                    )
                    if node_types[next_item] == "choice":
                        choice_elements = build_choice(next_item, valid_transitions)
                        paths[index].append((choice_elements[0], None))
                        join = choice_elements[1]
                    elif node_types[next_item] == "fork":
                        fork_elements = build_fork(next_item, valid_transitions)
                        paths[index].append((fork_elements[0], None))
                    elif node_types[next_item] == "join":
                        join = next_item

            return Fork(*[Path(*path_items) for path_items in paths]), join

        def build_inner_path(
            start: str,
            valid_transitions: dict[str, list[tuple[str, str, None | list[str]]]],
        ) -> (list[tuple[str | Choice | Fork, None | list[str]]], str | None):
            join = None
            path_items = []
            if start not in valid_transitions or len(valid_transitions[start]) == 0:
                return path_items, join

            previous_item = start
            next_item = valid_transitions[previous_item][0][1]
            next_value = valid_transitions[previous_item][0][2]

            while next_item not in node_types:
                path_items.append((next_item, next_value))
                valid_transitions[previous_item].remove(
                    (previous_item, next_item, next_value)
                )
                if (
                    next_item not in valid_transitions
                    or len(valid_transitions[next_item]) == 0
                ):
                    break

                previous_item = next_item
                next_item = valid_transitions[previous_item][0][1]
                next_value = valid_transitions[previous_item][0][2]

                if (previous_item, next_item, next_value) not in valid_transitions[
                    previous_item
                ]:
                    break
            if next_item in node_types:
                valid_transitions[previous_item].remove(
                    (previous_item, next_item, next_value)
                )
                if node_types[next_item] == "choice":
                    choice_elements = build_choice(next_item, valid_transitions)
                    path_items.append((choice_elements[0], None))
                    join = choice_elements[1]
                elif node_types[next_item] == "fork":
                    fork_elements = build_fork(next_item, valid_transitions)
                    path_items.append((fork_elements[0], None))
                    inner_path_elements = build_inner_path(
                        fork_elements[1], valid_transitions
                    )
                    path_items.extend(inner_path_elements[0])
                elif node_types[next_item] == "join":
                    join = next_item

            return path_items, join

        def build_path(
            start: str,
            value: str | None,
            valid_transitions: dict[str, list[tuple[str, str, None | list[str]]]],
        ) -> Path:
            open_transitions = deepcopy(valid_transitions)
            path_items = [(start, value)]

            if start not in valid_transitions:
                return Path(*path_items)

            previous_item = start
            next_item = valid_transitions[previous_item][0][1]
            next_value = valid_transitions[previous_item][0][2]
            start_length = 1
            while next_item not in node_types:
                path_items.append((next_item, next_value))
                open_transitions[previous_item].remove(
                    (previous_item, next_item, next_value)
                )
                start_length += 1

                if next_item not in valid_transitions:
                    return Path(*path_items)

                previous_item = next_item
                next_item = valid_transitions[previous_item][0][1]
                next_value = valid_transitions[previous_item][0][2]

            end_transitions = []
            for state_transitions in valid_transitions.values():
                for transition in state_transitions:
                    if transition[1] not in valid_transitions:
                        end_transitions.append(
                            (transition[0], transition[1], transition[2])
                        )
            if len(end_transitions) > 1:
                if (
                    len(
                        list(
                            set(
                                [
                                    None if t[2] is None else ",".join(t[2])
                                    for t in end_transitions
                                ]
                            )
                        )
                    )
                    > 1
                ):
                    raise RuntimeError()
                if len(list(set([t[1] for t in end_transitions]))) > 1:
                    raise RuntimeError()

            if (end_transitions[0][1], end_transitions[0][2]) in path_items:
                return Path(*path_items)
            path_items.append((end_transitions[0][1], end_transitions[0][2]))

            if len(end_transitions) == 1:
                revs = reverse_transitions(end_transitions[0][1], open_transitions)
                while len(revs) == 1:
                    if (revs[0][0], revs[0][2]) in path_items:
                        break
                    if revs[0][0] in node_types:
                        break
                    path_items.insert(-1, (revs[0][0], revs[0][2]))
                    open_transitions[revs[0][0]].remove(
                        (revs[0][0], revs[0][1], revs[0][2])
                    )
                    revs = reverse_transitions(revs[0][0], open_transitions)
            else:
                for end_transition in end_transitions:
                    open_transitions[end_transition[0]].remove(
                        (end_transition[0], end_transition[1], end_transition[2])
                    )

            open_transitions = {k: v for k, v in open_transitions.items() if len(v) > 0}
            if next_item in open_transitions and next_item in node_types:
                revs = reverse_transitions(next_item, open_transitions)
                for rev in revs:
                    open_transitions[rev[0]].remove((rev[0], rev[1], rev[2]))
                if node_types[next_item] == "choice":
                    path_items.insert(
                        start_length,
                        (build_choice(next_item, open_transitions)[0], None),
                    )
                elif node_types[next_item] == "fork":
                    path_items.insert(
                        start_length, (build_fork(next_item, open_transitions)[0], None)
                    )
            return Path(*path_items)

        try:
            main_path = build_path("InitialState", None, deepcopy(transitions))
            return StateMachine(main_path)
        except Exception:
            return None

    @classmethod
    def handle_get(cls, path: str, **kwargs) -> dict[str, Any]:
        if path == "states":
            states = []
            for item in inspect.getmembers(perseus.states, inspect.isclass):
                if (
                    issubclass(item[1], perseus.states.BaseState)
                    and item[0] != "BaseState"
                    and item[0] != "PushState"
                ):
                    states.append(item[0])
            return {"states": states}
        elif path == "state-machines":
            db_manager = DatabaseManager()
            state_machines = db_manager.get_items(StoredStateMachine)
            if state_machines is None:
                return {"state_machines": []}
            return {"state_machines": [s.json_repr() for s in state_machines]}

    @classmethod
    def handle_post(
        cls,
        path: str,
        state_machine_id: str | None = None,
        state_machine_graph: str | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        if state_machine_id is None or state_machine_graph is None:
            return {"result": False}
        db_manager = DatabaseManager()
        state_machine = StateMachineManager.from_mermaid(state_machine_graph)
        if path == "test":
            return {
                "graph": None if state_machine is None else state_machine.to_mermaid()
            }
        elif path == "update":
            stored = db_manager.get_item(
                StoredStateMachine, search_filter={"state_machine_id": state_machine_id}
            )
            if stored is None:
                return {"result": False}
            stored.state_machine = state_machine
            return {"result": db_manager.add_item(stored) is not None}
        elif path == "create":
            return {
                "result": db_manager.add_item(
                    StoredStateMachine(
                        state_machine_id=state_machine_id, state_machine=state_machine
                    )
                )
                is not None
            }
        return {"result": False}

    @classmethod
    def handle_delete(cls, path: str, **kwargs) -> dict[str, Any]:
        db_manager = DatabaseManager()
        stored = db_manager.get_item(
            StoredStateMachine, search_filter={"state_machine_id": path}
        )
        if stored is None:
            return {"result": False}
        return {"result": db_manager.delete_item(stored) is True}
