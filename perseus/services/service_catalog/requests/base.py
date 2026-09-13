from abc import ABC, abstractmethod
from enum import Enum

from perseus.datamanager import (
    ComputeProject,
    Person,
    Project,
    ServiceCatalogItem,
    ServiceCatalogRequest,
    ServiceCatalogPermission,
)


class ServiceCatalogRequestState(Enum):
    REQUESTED = "REQUESTED"
    APPROVED_BY_PI_PC = "APPROVED_BY_PI_PC"
    APPROVED_BY_HPC_CENTER = "APPROVED_BY_HPC_CENTER"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class ServiceCatalogRequestDecision(Enum):
    APPROVE = "approve"
    REJECT = "reject"


class ServiceCatalogRequestStateError(ValueError):
    pass


class ServiceCatalogApprovalNotRequiredError(ValueError):
    pass


class ServiceCatalogRequestAlreadyExistsError(ValueError):
    pass


class ServiceCatalogItemNotAvailableError(ValueError):
    pass


class ServiceCatalogComputeProjectNotFoundError(ValueError):
    pass


class ServiceCatalogRequestManager(ABC):
    @abstractmethod
    def find(self, request_oid: str) -> ServiceCatalogRequest | None:
        pass

    @abstractmethod
    def find_by(
        self,
        *,
        project: Project | None = None,
        compute_project: ComputeProject | None = None,
        person: Person | None = None,
        requests_hpc_center: bool | None = None,
        states: list[ServiceCatalogRequestState] | None = None,
    ) -> list[ServiceCatalogRequest]:
        pass

    @abstractmethod
    def add(
        self,
        *,
        project: Project,
        compute_project_id: str,
        service_catalog_item: ServiceCatalogItem,
        person: Person | None,
        by: Person,
    ) -> ServiceCatalogRequest:
        pass

    @abstractmethod
    def update(self, request: ServiceCatalogRequest):
        pass

    @abstractmethod
    def approve(
        self,
        *,
        request: ServiceCatalogRequest,
        permission: ServiceCatalogPermission,
        by: Person,
    ):
        pass

    @abstractmethod
    def reject(
        self,
        *,
        request: ServiceCatalogRequest,
        permission: ServiceCatalogPermission,
        by: Person,
    ):
        pass
