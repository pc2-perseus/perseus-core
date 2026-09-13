from perseus.datamanager.ProjectWorkflow.ConditionContext import ConditionContext
from perseus.datamanager.ProjectWorkflow.WorkflowCondition import WorkflowCondition


def evaluate_conditions(
    conditions: list[WorkflowCondition] | None, context: ConditionContext
) -> bool:
    """
    Evaluates a list of workflow conditions.

    The conditions are combined strictly from left to right without any
    operator precedence. The logical_operation of a condition connects it to
    the condition following it, so ``[a (or), b (and), c]`` is evaluated as
    ``(a or b) and c``. The logical_operation of the last condition is unused.

    A workflow without conditions may always run, so an empty list evaluates
    to True.

    :param conditions: The conditions to evaluate
    :type conditions: list[WorkflowCondition] | None
    :param context: The context the conditions are evaluated against
    :type context: ConditionContext
    :return: True if the combined conditions are fulfilled, False otherwise
    :rtype: bool
    """
    if not conditions:
        return True

    result = conditions[0].check(context)
    for previous, condition in zip(conditions, conditions[1:]):
        # Python's "and"/"or" short circuit, so a condition that cannot change
        # the result anymore is never evaluated.
        if previous.logical_operation == "or":
            result = result or condition.check(context)
        else:
            result = result and condition.check(context)
    return result
