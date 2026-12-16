from abc import ABC, abstractmethod

from perseus.datamanager import AccountRequest, Person


class AccountRequestsDisabledError(PermissionError):
    pass


class AccountRequestConfigurationNotFoundError(LookupError):
    pass


class AccountRequestConfigurationError(ValueError):
    pass


class AccountRequestEligibilityError(ValueError):
    pass


class AccountRequestAlreadyExistsError(ValueError):
    pass


class AccountRequestSubmissionManager(ABC):
    @abstractmethod
    def find_own(self, person: Person) -> AccountRequest | None:
        pass

    @abstractmethod
    def submit(
        self,
        person: Person,
        tos_confirmation: bool,
        privacy_policy_confirmation: bool,
    ) -> AccountRequest:
        pass
