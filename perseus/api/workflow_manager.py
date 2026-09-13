from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, HTTPException, Query

from perseus.container import Container
from perseus.datamanager import DatabaseManager, FrontendMenuItem, ProjectWorkflow, Role
from perseus.datamanager.ProjectWorkflow import (
    Workflow,
    WorkflowConditionPayload,
    WorkflowExecution,
    WorkflowExecutionListResponse,
    WorkflowExecutionResponse,
    WorkflowListResponse,
    WorkflowPayload,
    WorkflowResponse,
    WorkflowSubscription,
    WorkflowSubscriptionListResponse,
    WorkflowSubscriptionPayload,
    WorkflowSubscriptionResponse,
)
from perseus.datamanager.ProjectWorkflow.Action import WorkflowActionPayloadUnion
from perseus.datamanager.ProjectWorkflow.Trigger import WorkflowTriggerPayloadUnion
from perseus.model import EmptyResponse
from perseus.security import CoreRoleName
from perseus.services.project_workflow.execution.base import WorkflowExecutionProvider
from perseus.services.project_workflow.subscription.base import (
    WorkflowSubscriptionProvider,
)
from perseus.services.project_workflow.workflow.base import WorkflowProvider

router: APIRouter = APIRouter(
    tags=["Workflow Manager"], prefix="/service/WorkflowManager"
)
SERVICE_NAME = "WorkflowManager"
SERVICE_PERMISSION_PATH = f"/service/{SERVICE_NAME}/*"
SERVICE_ROLES = (
    CoreRoleName.OWNER,
    CoreRoleName.CLUSTER_ADMIN,
    CoreRoleName.SUPPORT_L2,
    CoreRoleName.SUPPORT_L3,
    CoreRoleName.SCIENTIFIC_SUPPORT,
)


@inject
def initialize_permissions(
    db_manager: DatabaseManager = Provide[Container.db_manager],
):

    for role_name in SERVICE_ROLES:
        role = db_manager.get_item(Role, search_filter={"name": role_name.value})
        if role is None:
            continue

        role.add_permission("GET", SERVICE_PERMISSION_PATH)
        role.add_permission("POST", SERVICE_PERMISSION_PATH)
        role.add_permission("DELETE", SERVICE_PERMISSION_PATH)

        db_manager.add_item(role)

    menu_item = db_manager.get_item(
        FrontendMenuItem,
        search_filter={"id": SERVICE_NAME},
    )
    if menu_item is None:
        menu_item = FrontendMenuItem(id=SERVICE_NAME, name="Workflow Registry")

    menu_item.name = "Workflow Registry"
    menu_item.icon = "AppRegistration"
    menu_item.keyword = "service"
    menu_item.required_permissions.clear()
    menu_item.add_required_permission("GET", SERVICE_PERMISSION_PATH)
    menu_item.add_required_permission("POST", SERVICE_PERMISSION_PATH)
    menu_item.add_required_permission("DELETE", SERVICE_PERMISSION_PATH)

    db_manager.add_item(menu_item)


# ROUTES
@router.get(
    "/workflows",
    response_model=WorkflowListResponse,
    summary="Get all workflows",
)
@inject
def get_workflows(
    workflow_provider: Annotated[
        WorkflowProvider, Depends(Provide[Container.workflow_provider])
    ],
) -> WorkflowListResponse:
    return WorkflowListResponse(
        workflows=[
            _workflow_response(workflow)
            for workflow in workflow_provider.get_all_workflows()
        ]
    )


@router.get(
    "/subscriptions",
    response_model=WorkflowSubscriptionListResponse,
    summary="Get workflow subscriptions for a project",
)
@inject
def get_subscriptions(
    project_oid: str,
    subscription_provider: Annotated[
        WorkflowSubscriptionProvider,
        Depends(Provide[Container.subscription_provider]),
    ],
    execution_provider: Annotated[
        WorkflowExecutionProvider,
        Depends(Provide[Container.execution_provider]),
    ],
    page_size: int = Query(25, ge=1, le=1000),
    page_number: int = Query(1, ge=1),
) -> WorkflowSubscriptionListResponse:
    subscriptions = subscription_provider.get_subscriptions_for_project(
        project_oid,
        page_size=page_size,
        page_number=page_number,
    )
    return WorkflowSubscriptionListResponse(
        subscriptions=[
            _subscription_response(subscription, execution_provider)
            for subscription in subscriptions
        ]
    )


@router.get(
    "/executions",
    response_model=WorkflowExecutionListResponse,
    summary="Get workflow executions for a project",
)
@inject
def get_executions(
    project_oid: str,
    execution_provider: Annotated[
        WorkflowExecutionProvider,
        Depends(Provide[Container.execution_provider]),
    ],
    page_size: int = Query(25, ge=1, le=1000),
    page_number: int = Query(1, ge=1),
) -> WorkflowExecutionListResponse:
    return WorkflowExecutionListResponse(
        executions=[
            _execution_response(execution)
            for execution in execution_provider.get_executions_for_project(
                project_oid,
                page_size=page_size,
                page_number=page_number,
            )
        ]
    )


@router.post(
    "/workflows/verify",
    response_model=EmptyResponse,
    summary="Verify a workflow",
)
@inject
def verify_workflow(
    workflow: WorkflowPayload,
    workflow_provider: Annotated[
        WorkflowProvider, Depends(Provide[Container.workflow_provider])
    ],
) -> EmptyResponse:
    validation = workflow_provider.validate_workflow(workflow)
    if not validation.is_valid:
        raise HTTPException(status_code=400, detail=validation.errors)
    return EmptyResponse()


@router.post(
    "/workflows/triggers/verify",
    response_model=EmptyResponse,
    summary="Verify a workflow trigger",
)
@inject
def verify_workflow_trigger(
    trigger: WorkflowTriggerPayloadUnion,
    workflow_provider: Annotated[
        WorkflowProvider, Depends(Provide[Container.workflow_provider])
    ],
) -> EmptyResponse:
    validation = workflow_provider.validate_workflow_trigger(trigger)
    if not validation.is_valid:
        raise HTTPException(status_code=400, detail=validation.errors)
    return EmptyResponse()


@router.post(
    "/workflows/conditions/verify",
    response_model=EmptyResponse,
    summary="Verify a workflow condition",
)
@inject
def verify_workflow_condition(
    condition: WorkflowConditionPayload,
    workflow_provider: Annotated[
        WorkflowProvider, Depends(Provide[Container.workflow_provider])
    ],
) -> EmptyResponse:
    validation = workflow_provider.validate_workflow_condition(condition)
    if not validation.is_valid:
        raise HTTPException(status_code=400, detail=validation.errors)
    return EmptyResponse()


@router.post(
    "/workflows/actions/verify",
    response_model=EmptyResponse,
    summary="Verify a workflow action",
)
@inject
def verify_workflow_action(
    action: WorkflowActionPayloadUnion,
    workflow_provider: Annotated[
        WorkflowProvider, Depends(Provide[Container.workflow_provider])
    ],
) -> EmptyResponse:
    validation = workflow_provider.validate_workflow_action(action)
    if not validation.is_valid:
        raise HTTPException(status_code=400, detail=validation.errors)
    return EmptyResponse()


@router.post(
    "/workflows",
    response_model=EmptyResponse,
    summary="Create a workflow",
    description=(
        "Every trigger and action in the request body must include its `type` field. "
        "Supported trigger types are `time` and `event`; supported action types are "
        "`send_email` and `event_trigger`."
    ),
)
@inject
def create_workflow(
    workflow: WorkflowPayload,
    workflow_provider: Annotated[
        WorkflowProvider, Depends(Provide[Container.workflow_provider])
    ],
) -> EmptyResponse:
    try:
        workflow_provider.create_workflow(workflow)
    except RuntimeError as exception:
        raise HTTPException(status_code=500, detail=str(exception)) from exception
    return EmptyResponse()


@router.post(
    "/workflows/{workflow_oid}",
    response_model=EmptyResponse,
    summary="Update a workflow",
    description=(
        "Every trigger and action in the request body must include its `type` field. "
        "Supported trigger types are `time` and `event`; supported action types are "
        "`send_email` and `event_trigger`."
    ),
)
@inject
def update_workflow(
    workflow_oid: str,
    workflow: WorkflowPayload,
    workflow_provider: Annotated[
        WorkflowProvider, Depends(Provide[Container.workflow_provider])
    ],
) -> EmptyResponse:
    try:
        workflow_provider.update_workflow(workflow_oid, workflow)
    except ValueError as exception:
        raise HTTPException(status_code=404, detail=str(exception)) from exception
    except RuntimeError as exception:
        raise HTTPException(status_code=500, detail=str(exception)) from exception
    return EmptyResponse()


@router.delete(
    "/workflows",
    response_model=EmptyResponse,
    summary="Delete a workflow",
)
@inject
def delete_workflow(
    workflow_oid: str,
    workflow_provider: Annotated[
        WorkflowProvider, Depends(Provide[Container.workflow_provider])
    ],
) -> EmptyResponse:
    if not workflow_provider.delete_workflow(workflow_oid):
        raise HTTPException(status_code=404, detail="Workflow not found")
    return EmptyResponse()


@router.post(
    "/subscriptions",
    response_model=EmptyResponse,
    summary="Create a workflow subscription",
)
@inject
def create_subscription(
    subscription: WorkflowSubscriptionPayload,
    subscription_provider: Annotated[
        WorkflowSubscriptionProvider,
        Depends(Provide[Container.subscription_provider]),
    ],
) -> EmptyResponse:
    try:
        subscription_provider.create_subscription(subscription)
    except RuntimeError as exception:
        raise HTTPException(status_code=500, detail=str(exception)) from exception
    return EmptyResponse()


@router.post(
    "/subscriptions/{subscription_oid}",
    response_model=EmptyResponse,
    summary="Update a workflow subscription",
)
@inject
def update_subscription(
    subscription_oid: str,
    subscription: WorkflowSubscriptionPayload,
    subscription_provider: Annotated[
        WorkflowSubscriptionProvider,
        Depends(Provide[Container.subscription_provider]),
    ],
) -> EmptyResponse:
    try:
        subscription_provider.update_subscription(subscription_oid, subscription)
    except ValueError as exception:
        raise HTTPException(status_code=404, detail=str(exception)) from exception
    except RuntimeError as exception:
        raise HTTPException(status_code=500, detail=str(exception)) from exception
    return EmptyResponse()


@router.delete(
    "/subscriptions",
    response_model=EmptyResponse,
    summary="Delete a workflow subscription",
)
@inject
def delete_subscription(
    subscription_oid: str,
    subscription_provider: Annotated[
        WorkflowSubscriptionProvider,
        Depends(Provide[Container.subscription_provider]),
    ],
) -> EmptyResponse:
    if not subscription_provider.delete_subscription(subscription_oid):
        raise HTTPException(status_code=404, detail="Workflow subscription not found")
    return EmptyResponse()


# HELPER
def _subscription_response(
    subscription: WorkflowSubscription,
    execution_provider: WorkflowExecutionProvider,
) -> WorkflowSubscriptionResponse:
    return WorkflowSubscriptionResponse(
        _id=str(subscription.db_id) if subscription.db_id is not None else None,
        project_oid=subscription.project_oid,
        workflow_oid=subscription.workflow_oid,
        enabled=subscription.enabled,
        start=subscription.start,
        end=subscription.end,
        number_of_executions=execution_provider.get_number_of_executions_for_subscription(
            subscription.project_oid, subscription.workflow_oid
        ),
    )


def _execution_response(execution: WorkflowExecution) -> WorkflowExecutionResponse:
    return WorkflowExecutionResponse(
        _id=str(execution.db_id) if execution.db_id is not None else None,
        project_oid=execution.project_oid,
        workflow_oid=execution.workflow_oid,
        executed=execution.executed,
        status=execution.status,
        error=execution.error,
        failed_action_index=execution.failed_action_index,
    )


def _workflow_response(workflow: Workflow) -> WorkflowResponse:
    return WorkflowResponse(
        _id=str(workflow.db_id) if workflow.db_id is not None else None,
        name=workflow.name,
        description=workflow.description,
        tags=workflow.tags,
        cooldown=workflow.cooldown,
        repetitions=workflow.repetitions,
        triggers=[trigger.get_response() for trigger in workflow.triggers],
        conditions=(
            [
                {
                    "expression": condition.expression,
                    "logical_operation": condition.logical_operation,
                }
                for condition in workflow.conditions
            ]
            if workflow.conditions is not None
            else None
        ),
        actions=(
            [action.get_response() for action in workflow.actions]
            if workflow.actions is not None
            else None
        ),
    )
