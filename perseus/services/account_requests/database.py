from dataclasses import replace

from perseus.datamanager import AccountRequest, AccountRequestStatus, DatabaseManager

from .base import (
    AccountRequestManager,
    AccountRequestNotFoundError,
    AccountRequestPersistenceError,
    AccountRequestStateError,
)


class DatabaseAccountRequestManager(AccountRequestManager):
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager

    def find_open(self) -> list[AccountRequest]:
        requests = self.db_manager.get_items(
            AccountRequest,
            search_filter={
                "$or": [
                    {"status": AccountRequestStatus.OPEN.value},
                    {"status": {"$exists": False}},
                ]
            },
        )
        if requests is None:
            raise AccountRequestPersistenceError("Could not fetch account requests")
        return requests

    def decide(self, request_oid: str, status: AccountRequestStatus) -> AccountRequest:
        if status not in (AccountRequestStatus.APPROVED, AccountRequestStatus.DENIED):
            raise ValueError("Decision must be APPROVED or DENIED")
        request = self.db_manager.get_item(AccountRequest, oid=request_oid)
        if request is None:
            raise AccountRequestNotFoundError("Request not found")
        if request.status is not AccountRequestStatus.OPEN:
            raise AccountRequestStateError("Request must be in state OPEN")

        updated = replace(request, status=status)
        saved = self.db_manager.update_item_if(
            updated,
            # Missing status loads as OPEN in AccountRequest.load(). Match that
            # default atomically as well, without treating explicit null as OPEN.
            search_filter={
                "$or": [
                    {"status": AccountRequestStatus.OPEN.value},
                    {"status": {"$exists": False}},
                ]
            },
        )
        if saved is None:
            raise AccountRequestPersistenceError("Could not save account request")
        if not saved:
            if self.db_manager.get_item(AccountRequest, oid=request_oid) is None:
                raise AccountRequestNotFoundError("Request not found")
            raise AccountRequestStateError("Request must be in state OPEN")
        return updated
