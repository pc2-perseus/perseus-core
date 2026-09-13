import ast
import re
from dataclasses import dataclass, field
from typing import Any, Final, Literal

from pydantic import BaseModel
from simpleeval import InvalidExpression, SimpleEval

from perseus.datamanager import DatabaseItem
from perseus.datamanager.ProjectWorkflow.ConditionContext import (
    ALLOWED_NAMES,
    ConditionContext,
)
from perseus.documentation.EndpointDocumentationProperty import (
    EndpointDocumentationProperty,
)
from perseus.documentation.EndpointDocumentationPropertyType import (
    EndpointDocumentationPropertyType,
)
from perseus.logger import development_logger, production_logger

LogicalOperation = Literal["and", "or"]

MAX_EXPRESSION_LENGTH: Final[int] = 1000


@dataclass(kw_only=True)
class WorkflowCondition(DatabaseItem):
    """
    A single condition deciding whether a workflow may run.

    The condition is a python-like expression that evaluates to True or False.
    It is parsed into an abstract syntax tree once when the condition is
    created and then evaluated against a ConditionContext whenever a workflow
    is checked. Expressions are never executed with eval(), only a restricted
    set of names and functions is reachable (see ConditionContext).

    A malformed expression or an unknown name is rejected right away by raising
    a ValueError. Failures that can only happen while evaluating are logged and
    make the condition evaluate to False, so a broken condition never lets a
    workflow run.

    The logical_operation connects this condition to the *next* condition of a
    workflow, see evaluate_conditions.

    :param expression: The expression used to check if this condition is fulfilled
    :type expression: str
    :param logical_operation: How this condition is combined with the next one
    :type logical_operation: LogicalOperation
    """

    expression: str
    logical_operation: LogicalOperation = "and"
    _parsed: Any = field(default=None, init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        self._parsed = self._parse_expression()

    def _parse_expression(self) -> Any:
        if self.logical_operation not in ("and", "or"):
            raise ValueError(
                f"Invalid logical operation '{self.logical_operation}', "
                "expected 'and' or 'or'"
            )
        if len(self.expression) > MAX_EXPRESSION_LENGTH:
            raise ValueError(
                f"Condition expression is longer than {MAX_EXPRESSION_LENGTH} characters"
            )

        try:
            parsed = SimpleEval.parse(self.expression)
        except (SyntaxError, ValueError, InvalidExpression) as exception:
            raise ValueError(
                f"Invalid condition expression '{self.expression}': {exception}"
            ) from exception

        if not isinstance(parsed, ast.Expr):
            raise ValueError(
                f"Condition expression '{self.expression}' is not an expression"
            )

        # Names bound by a comprehension are local to the expression.
        bound_names = {
            target.id
            for node in ast.walk(parsed)
            if isinstance(node, ast.comprehension)
            for target in ast.walk(node.target)
            if isinstance(target, ast.Name)
        }
        unknown_names = sorted(
            {
                node.id
                for node in ast.walk(parsed)
                if isinstance(node, ast.Name)
                and node.id not in ALLOWED_NAMES
                and node.id not in bound_names
            }
        )
        if unknown_names:
            raise ValueError(
                f"Unknown name(s) in condition expression '{self.expression}': "
                f"{', '.join(unknown_names)}"
            )
        return parsed

    def check(self, context: ConditionContext) -> bool:
        """
        Checks whether this condition is fulfilled for the evaluated project.

        :param context: The context the expression is evaluated against
        :type context: ConditionContext
        :return: True if the condition is fulfilled, False otherwise or if the
            expression could not be evaluated
        :rtype: bool
        """
        try:
            return bool(
                context.evaluator.eval(self.expression, previously_parsed=self._parsed)
            )
        except (
            InvalidExpression,
            re.error,
            ArithmeticError,
            AttributeError,
            IndexError,
            KeyError,
            TypeError,
            ValueError,
        ) as exception:
            production_logger.error(
                "Workflow condition '%s' could not be evaluated: %s",
                self.expression,
                exception,
            )
            development_logger.error(exception, exc_info=True)
            return False

    def db_repr(self) -> dict[str, Any]:
        # The parsed syntax tree is rebuilt on load and must not be persisted.
        return {
            key: value for key, value in super().db_repr().items() if key != "_parsed"
        }


class WorkflowConditionPayload(BaseModel):
    expression: str
    logical_operation: str


class WorkflowConditionResponse(WorkflowConditionPayload):
    pass
