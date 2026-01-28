"""Base checker interface and result types."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Protocol

from structlint.models import FieldInfo, StructInfo


class Severity(Enum):
    """Severity level for check issues."""

    ERROR = "error"
    """Critical issue that must be fixed."""

    WARNING = "warning"
    """Potential issue that should be reviewed."""

    INFO = "info"
    """Informational note."""


@dataclass
class CheckIssue:
    """A single issue found during checking."""

    severity: Severity
    """Issue severity level."""

    message: str
    """Human-readable description of the issue."""

    go_field: FieldInfo | None = None
    """Related Go field, if applicable."""

    rust_field: FieldInfo | None = None
    """Related Rust field, if applicable."""

    suggestion: str | None = None
    """Suggested fix for the issue."""


@dataclass
class CheckResult:
    """Result of running a checker on a struct pair."""

    checker_name: str
    """Name of the checker that produced this result."""

    struct_name: str
    """Name of the struct being checked."""

    issues: list[CheckIssue] = field(default_factory=list)
    """List of issues found."""

    @property
    def has_errors(self) -> bool:
        """Check if there are any error-level issues."""
        return any(i.severity == Severity.ERROR for i in self.issues)

    @property
    def has_warnings(self) -> bool:
        """Check if there are any warning-level issues."""
        return any(i.severity == Severity.WARNING for i in self.issues)

    @property
    def error_count(self) -> int:
        """Count of error-level issues."""
        return sum(1 for i in self.issues if i.severity == Severity.ERROR)

    @property
    def warning_count(self) -> int:
        """Count of warning-level issues."""
        return sum(1 for i in self.issues if i.severity == Severity.WARNING)


class Checker(Protocol):
    """Protocol for struct checkers."""

    @property
    def name(self) -> str:
        """Checker name for identification."""
        ...

    def check(
        self,
        go_struct: StructInfo,
        rust_struct: StructInfo,
    ) -> CheckResult:
        """Run the check on a struct pair.

        Args:
            go_struct: Go struct definition
            rust_struct: Rust struct definition

        Returns:
            CheckResult with any issues found
        """
        ...
