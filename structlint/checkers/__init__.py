"""Checkers for comparing Go and Rust struct definitions."""

from structlint.checkers.base import (
    Checker,
    CheckResult,
    CheckIssue,
    Severity,
)
from structlint.checkers.completeness import CompletenessChecker
from structlint.checkers.type_check import TypeChecker
from structlint.checkers.json_name import JsonNameChecker
from structlint.checkers.optionality import OptionalityChecker

__all__ = [
    # Base types
    "Checker",
    "CheckResult",
    "CheckIssue",
    "Severity",
    # Checkers
    "CompletenessChecker",
    "TypeChecker",
    "JsonNameChecker",
    "OptionalityChecker",
    # Convenience
    "all_checkers",
    "run_all_checks",
]


def all_checkers() -> list[Checker]:
    """Get list of all available checkers."""
    return [
        CompletenessChecker(),
        TypeChecker(),
        JsonNameChecker(),
        OptionalityChecker(),
    ]


def run_all_checks(
    go_struct,
    rust_struct,
) -> list[CheckResult]:
    """Run all checkers on a struct pair.

    Args:
        go_struct: Go struct definition
        rust_struct: Rust struct definition

    Returns:
        List of CheckResult from all checkers
    """
    results = []
    for checker in all_checkers():
        result = checker.check(go_struct, rust_struct)
        results.append(result)
    return results
