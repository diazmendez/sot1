import ast
import operator
from collections import Counter
from typing import List

from src.schemas.problem import NormalizationResult


ALLOWED_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}


def _safe_eval(node):
    if isinstance(node, ast.Expression):
        return _safe_eval(node.body)

    if isinstance(node, ast.BinOp):
        op_type = type(node.op)
        if op_type not in ALLOWED_OPERATORS:
            raise ValueError("Operator not allowed")
        left = _safe_eval(node.left)
        right = _safe_eval(node.right)
        if op_type is ast.Div and right == 0:
            raise ValueError("Division by zero")
        return ALLOWED_OPERATORS[op_type](left, right)

    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value

    raise ValueError("Invalid expression")


def _extract_numbers(node):
    numbers = []

    for child in ast.walk(node):
        if isinstance(child, ast.Constant) and isinstance(child.value, (int, float)):
            numbers.append(child.value)

    return numbers


def normalize_countdown_answer(
    expression: str,
    target: int,
    numbers: List[int],
) -> NormalizationResult:
    try:
        tree = ast.parse(expression, mode="eval")
        used_numbers = _extract_numbers(tree)

        if Counter(used_numbers) != Counter(numbers):
            return NormalizationResult(
                normalizable=True,
                is_correct=False,
                normalized_answer=expression,
                error="Expression does not use each provided number exactly once",
            )

        value = _safe_eval(tree)

        return NormalizationResult(
            normalizable=True,
            is_correct=abs(value - target) < 1e-9,
            normalized_answer=expression,
            error=None,
        )

    except Exception as exc:
        return NormalizationResult(
            normalizable=False,
            is_correct=False,
            normalized_answer=None,
            error=str(exc),
        )