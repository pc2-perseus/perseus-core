from abc import ABC, abstractmethod

from perseus.datamanager import AccountRequest, AccountRequestStatus


class AccountRequestNotFoundError(LookupError):
    pass


class AccountRequestStateError(ValueError):
    pass


class AccountRequestPersistenceError(RuntimeError):
    pass


class AccountRequestManager(ABC):
    @abstractmethod
    def find_open(self) -> list[AccountRequest]:
        pass

    @abstractmethod
    def decide(self, request_oid: str, status: AccountRequestStatus) -> AccountRequest:
        pass
