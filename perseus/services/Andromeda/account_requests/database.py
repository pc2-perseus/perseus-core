from pydantic import ValidationError
from pymongo.errors import DuplicateKeyError, PyMongoError

from perseus.datamanager import (
    AccountRequest,
    AndromedaConfiguration,
    Country,
    DatabaseManager,
    Institute,
    Person,
)
from perseus.model.andromeda.configuration import ProfileConfiguration
from perseus.services.account_requests import AccountRequestPersistenceError
from perseus.services.Andromeda.User import EMAIL_REGEX

from .base import (
    AccountRequestAlreadyExistsError,
    AccountRequestConfigurationError,
    AccountRequestConfigurationNotFoundError,
    AccountRequestEligibilityError,
    AccountRequestsDisabledError,
    AccountRequestSubmissionManager,
)


class DatabaseAccountRequestSubmissionManager(AccountRequestSubmissionManager):
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager

    def _configuration(self) -> ProfileConfiguration:
        configuration = self.db_manager.get_item(AndromedaConfiguration)
        if configuration is None:
            raise AccountRequestConfigurationNotFoundError("Config not found")
        try:
            profile = ProfileConfiguration.model_validate(
                configuration.module_configurations.get("profile", {})
            )
        except (ValidationError, AttributeError) as error:
            raise AccountRequestConfigurationError(
                "Invalid profile configuration"
            ) from error
        if not profile.account_requests_enabled:
            raise AccountRequestsDisabledError("Account requests are disabled")
        return profile

    def _find(self, person: Person) -> AccountRequest | None:
        if person.db_id is None:
            raise AccountRequestEligibilityError("Person has no database ID")
        # get_items distinguishes an empty result from a database failure.
        # It also ensures the unique index before any submission is attempted.
        try:
            items = self.db_manager.get_items(
                AccountRequest, search_filter={"person_oid": str(person.db_id)}, size=1
            )
        except PyMongoError as error:
            raise AccountRequestPersistenceError(
                "Could not fetch account request"
            ) from error
        if items is None:
            raise AccountRequestPersistenceError("Could not fetch account request")
        return items[0] if items else None

    def find_own(self, person: Person) -> AccountRequest | None:
        self._configuration()
        return self._find(person)

    def _check_profile(self, person: Person) -> None:
        for name in ("firstname", "lastname", "email"):
            value = getattr(person, name)
            if not isinstance(value, str) or not value.strip():
                raise AccountRequestEligibilityError(
                    f"Incomplete profile: {name} is required"
                )
        if EMAIL_REGEX.fullmatch(person.email.strip()) is None:
            raise AccountRequestEligibilityError("Invalid email address")
        if (
            not isinstance(person.affiliation_oid, str)
            or not person.affiliation_oid.strip()
        ):
            raise AccountRequestEligibilityError(
                "Incomplete profile: affiliation is required"
            )
        if self.db_manager.get_item(Institute, oid=person.affiliation_oid) is None:
            raise AccountRequestEligibilityError("Affiliation not found")
        if not person.nationalities or not all(
            isinstance(country, Country) for country in person.nationalities
        ):
            raise AccountRequestEligibilityError(
                "Incomplete profile: nationalities are required"
            )

    def submit(
        self,
        person: Person,
        tos_confirmation: bool,
        privacy_policy_confirmation: bool,
    ) -> AccountRequest:
        profile = self._configuration()
        if person.username is not None:
            raise AccountRequestEligibilityError("Person already has an HPC account")
        self._check_profile(person)
        if self._find(person) is not None:
            raise AccountRequestAlreadyExistsError("Account request already exists")
        if profile.account_requests_terms_of_service and tos_confirmation is not True:
            raise AccountRequestEligibilityError(
                "Terms of Service confirmation is required"
            )

        privacy_policy_required = bool(profile.account_requests_privacy_policy.strip())
        if privacy_policy_required and privacy_policy_confirmation is not True:
            raise AccountRequestEligibilityError(
                "Privacy policy confirmation is required"
            )

        # Terms of Service confirmation remains true even when no terms are configured.
        request = AccountRequest(
            person_oid=str(person.db_id),
            tos_confirmation=True,
            privacy_policy_confirmation=privacy_policy_required,
        )
        try:
            oid = self.db_manager.add_item(request)
        except DuplicateKeyError as error:
            # The unique person_oid index arbitrates competing submissions.
            raise AccountRequestAlreadyExistsError(
                "Account request already exists"
            ) from error
        except PyMongoError as error:
            raise AccountRequestPersistenceError(
                "Could not save account request"
            ) from error
        if oid is None:
            raise AccountRequestPersistenceError("Could not save account request")
        return request
