from copy import deepcopy

from perseus.datamanager import (
    ComputeProject,
    DatabaseManager,
    Person,
    Project,
    ServiceCatalogItem,
    ServiceCatalogPermission,
    ServiceCatalogRequest,
)
from perseus.services.security import AccessControl
from perseus.services.service_catalog.available import (
    ServiceCatalogAvailableItemManager,
)
from perseus.state_machine import Choice, Event, Path, StateMachine

from .. import ServiceCatalogItemManager
from .base import (
    ServiceCatalogComputeProjectNotFoundError,
    ServiceCatalogItemNotAvailableError,
    ServiceCatalogRequestAlreadyExistsError,
    ServiceCatalogRequestDecision,
    ServiceCatalogRequestManager,
    ServiceCatalogRequestState,
    ServiceCatalogRequestStateError,
)

DEFAULT_STATE_MACHINE = StateMachine(
    Path(
        (ServiceCatalogRequestState.REQUESTED.value, None),
        (
            Choice(
                Path(
                    (
                        ServiceCatalogRequestState.APPROVED_BY_PI_PC.value,
                        [ServiceCatalogRequestDecision.APPROVE.value],
                    ),
                    (
                        Choice(
                            Path(
                                (
                                    ServiceCatalogRequestState.APPROVED_BY_HPC_CENTER.value,
                                    [ServiceCatalogRequestDecision.APPROVE.value],
                                ),
                                (
                                    Choice(
                                        Path(
                                            (
                                                ServiceCatalogRequestState.APPROVED.value,
                                                [
                                                    ServiceCatalogRequestDecision.APPROVE.value
                                                ],
                                            )
                                        ),
                                        Path(
                                            (
                                                ServiceCatalogRequestState.REJECTED.value,
                                                [
                                                    ServiceCatalogRequestDecision.REJECT.value
                                                ],
                                            )
                                        ),
                                    ),
                                    None,
                                ),
                            ),
                            Path(
                                (
                                    ServiceCatalogRequestState.REJECTED.value,
                                    [ServiceCatalogRequestDecision.REJECT.value],
                                )
                            ),
                        ),
                        None,
                    ),
                ),
                Path(
                    (
                        ServiceCatalogRequestState.REJECTED.value,
                        [ServiceCatalogRequestDecision.REJECT.value],
                    )
                ),
            ),
            None,
        ),
    )
)


def _current_state(
    request: ServiceCatalogRequest,
) -> ServiceCatalogRequestState:
    states = request.state_machine.current_states()
    if len(states) != 1:
        raise ServiceCatalogRequestStateError("Service request is in an invalid state")

    return ServiceCatalogRequestState(states[0])


class DatabaseServiceCatalogRequestManager(ServiceCatalogRequestManager):
    def __init__(
        self,
        db_manager: DatabaseManager,
        access_control: AccessControl,
        item_manager: ServiceCatalogItemManager,
        available_item_manager: ServiceCatalogAvailableItemManager,
    ):
        self.db_manager = db_manager
        self.access_control = access_control
        self.item_manager = item_manager
        self.available_item_manager = available_item_manager

    def find(self, request_oid: str) -> ServiceCatalogRequest | None:
        return self.db_manager.get_item(ServiceCatalogRequest, oid=request_oid)

    def find_by(
        self,
        *,
        project: Project | None = None,
        compute_project: ComputeProject | None = None,
        person: Person | None = None,
        requests_hpc_center: bool | None = None,
        states: list[ServiceCatalogRequestState] | None = None,
    ) -> list[ServiceCatalogRequest]:
        search_filter = {}
        if project is not None:
            search_filter["project_oid"] = str(project.db_id)
        if compute_project is not None:
            search_filter["compute_project_id"] = str(
                compute_project.compute_project_id
            )
        if person is not None:
            search_filter["person_oid"] = str(person.db_id)

        requests = self.db_manager.get_items(
            ServiceCatalogRequest,
            search_filter=search_filter,
        )

        if states is not None:
            state_values = {state.value for state in states}
            requests = [
                request
                for request in requests
                if any(
                    state in state_values
                    for state in request.state_machine.current_states()
                )
            ]

        if requests_hpc_center is None:
            return requests

        filtered_requests = []
        for request in requests:
            item = self.db_manager.get_item(
                ServiceCatalogItem,
                oid=request.service_catalog_item_oid,
            )
            if (
                item is None
                or ServiceCatalogPermission.HPC_CENTER not in item.required_permissions
            ):
                is_open_hpc_center_request = False
            else:
                current_states = request.state_machine.current_states()
                is_open_hpc_center_request = current_states == [
                    ServiceCatalogRequestState.APPROVED_BY_PI_PC.value
                ]

            if is_open_hpc_center_request == requests_hpc_center:
                filtered_requests.append(request)

        return filtered_requests

    def add(
        self,
        *,
        project: Project,
        compute_project_id: str,
        service_catalog_item: ServiceCatalogItem,
        person: Person | None,
        by: Person,
    ) -> ServiceCatalogRequest:
        current_user_oid = str(by.db_id)
        requester_is_pi_pc = self.access_control.is_pi_pc(project, current_user_oid)
        requester_oid = None if person is None else str(person.db_id)

        compute_project = next(
            (
                compute_project
                for compute_project in project.compute_projects
                if compute_project.compute_project_id == compute_project_id
            ),
            None,
        )
        if compute_project is None:
            raise ServiceCatalogComputeProjectNotFoundError("Compute project not found")

        available_item = next(
            (
                item
                for item in self.available_item_manager.find_by(project=project)
                if item.project_oid == str(project.db_id)
                and item.service_catalog_item_oid == str(service_catalog_item.db_id)
            ),
            None,
        )
        if available_item is None:
            raise ServiceCatalogItemNotAvailableError(
                "Service catalog item is not available for this project"
            )

        existing_request = self.db_manager.get_item(
            ServiceCatalogRequest,
            search_filter={
                "project_oid": str(project.db_id),
                "compute_project_id": compute_project_id,
                "service_catalog_item_oid": str(service_catalog_item.db_id),
                "person_oid": requester_oid,
            },
        )
        if isinstance(existing_request, ServiceCatalogRequest):
            raise ServiceCatalogRequestAlreadyExistsError(
                "Service catalog request already exists"
            )

        request = ServiceCatalogRequest(
            project_oid=str(project.db_id),
            compute_project_id=compute_project_id,
            service_catalog_item_oid=str(service_catalog_item.db_id),
            person_oid=requester_oid,
            state_machine=deepcopy(DEFAULT_STATE_MACHINE),
        )
        self.update(request)

        if (
            requester_is_pi_pc
            and ServiceCatalogPermission.PI_PC
            in service_catalog_item.required_permissions
        ):
            self.approve(
                request=request,
                permission=ServiceCatalogPermission.PI_PC,
                by=by,
            )

        return request

    def update(self, request: ServiceCatalogRequest):
        self._auto_advance(request)
        if self.db_manager.add_item(request) is None:
            raise Exception("Could not save service catalog request")

    def approve(
        self,
        *,
        request: ServiceCatalogRequest,
        permission: ServiceCatalogPermission,
        by: Person,
    ):
        request.state_machine.add_event(
            Event(
                _current_state(request).value,
                value=ServiceCatalogRequestDecision.APPROVE.value,
                by=str(by.db_id),
            )
        )
        self.update(request)

    def reject(
        self,
        *,
        request: ServiceCatalogRequest,
        permission: ServiceCatalogPermission,
        by: Person,
    ):
        request.state_machine.add_event(
            Event(
                _current_state(request).value,
                value=ServiceCatalogRequestDecision.REJECT.value,
                by=str(by.db_id),
            )
        )
        self.update(request)

    # in the future we could do this with an event listener on state machine state changes
    # instead of calling this method manually
    def _auto_advance(self, request: ServiceCatalogRequest):
        item = self.item_manager.find(request.service_catalog_item_oid)
        if item is None:
            return

        if (
            ServiceCatalogRequestState.REQUESTED == _current_state(request)
            and ServiceCatalogPermission.PI_PC not in item.required_permissions
        ):
            # no PI/PC approval required
            request.state_machine.add_event(
                Event(
                    _current_state(request).value,
                    value=ServiceCatalogRequestDecision.APPROVE.value,
                    by="No PI/PC approval required (automatic)",
                )
            )

        if (
            ServiceCatalogRequestState.APPROVED_BY_PI_PC == _current_state(request)
            and ServiceCatalogPermission.HPC_CENTER not in item.required_permissions
        ):
            # no HPC center approval required
            request.state_machine.add_event(
                Event(
                    _current_state(request).value,
                    value=ServiceCatalogRequestDecision.APPROVE.value,
                    by="No HPC center approval required (automatic)",
                )
            )

        if ServiceCatalogRequestState.APPROVED_BY_HPC_CENTER == _current_state(request):
            request.state_machine.add_event(
                Event(
                    _current_state(request).value,
                    value=ServiceCatalogRequestDecision.APPROVE.value,
                    by="Approval (automatic)",
                )
            )

        if ServiceCatalogRequestState.APPROVED == _current_state(request):
            if not self.available_item_manager.enable(request):
                raise Exception("Could not enable available service catalog item")
