"""JSON name consistency checker.

Checks that Go json tags match Rust serde rename attributes.
"""

from structlint.models import FieldInfo, StructInfo
from structlint.checkers.base import CheckResult, CheckIssue, Severity
from structlint.naming import camel_to_snake, normalize_name


class JsonNameChecker:
    """Checks JSON name consistency between Go and Rust fields."""

    @property
    def name(self) -> str:
        return "json_name"

    def check(
        self,
        go_struct: StructInfo,
        rust_struct: StructInfo,
    ) -> CheckResult:
        """Check that JSON names match for matched fields.

        Args:
            go_struct: Go struct definition
            rust_struct: Rust struct definition

        Returns:
            CheckResult with JSON name mismatch issues
        """
        result = CheckResult(
            checker_name=self.name,
            struct_name=go_struct.name,
        )

        # Build Rust field lookup by snake_case name
        rust_by_name = {f.name: f for f in rust_struct.fields}
        for f in rust_struct.fields:
            normalized = normalize_name(f.name)
            if normalized != f.name:
                rust_by_name[normalized] = f

        # Check each Go field
        for go_field in go_struct.fields:
            rust_field = self._find_rust_field(go_field, rust_by_name)

            if rust_field is None:
                continue  # Completeness checker handles missing fields

            issue = self._check_json_name(go_field, rust_field)
            if issue:
                result.issues.append(issue)

        return result

    def _find_rust_field(
        self,
        go_field: FieldInfo,
        rust_by_name: dict[str, FieldInfo],
    ) -> FieldInfo | None:
        """Find matching Rust field by converted name."""
        expected_name = camel_to_snake(go_field.name)
        return rust_by_name.get(expected_name)

    def _check_json_name(
        self,
        go_field: FieldInfo,
        rust_field: FieldInfo,
    ) -> CheckIssue | None:
        """Check JSON name consistency.

        Args:
            go_field: Go field
            rust_field: Rust field

        Returns:
            CheckIssue if mismatch, None otherwise
        """
        go_json = go_field.json_name
        rust_json = rust_field.json_name

        # Both None is OK (embedded fields)
        if go_json is None and rust_json is None:
            return None

        # Go has json name but Rust doesn't
        if go_json and not rust_json:
            return CheckIssue(
                severity=Severity.ERROR,
                message=f"Missing JSON name in Rust: Go has '{go_json}'",
                go_field=go_field,
                rust_field=rust_field,
                suggestion=f'#[serde(rename = "{go_json}")]',
            )

        # Names don't match
        if go_json and rust_json and go_json != rust_json:
            return CheckIssue(
                severity=Severity.ERROR,
                message=f"JSON name mismatch: Go '{go_json}' vs Rust '{rust_json}'",
                go_field=go_field,
                rust_field=rust_field,
                suggestion=f'Change to #[serde(rename = "{go_json}")]',
            )

        return None
