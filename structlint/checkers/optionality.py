"""Optionality consistency checker.

Checks that Go optional fields (pointer/omitempty) match Rust Option<T>.
"""

from structlint.models import FieldInfo, StructInfo
from structlint.checkers.base import CheckResult, CheckIssue, Severity
from structlint.naming import camel_to_snake, normalize_name


class OptionalityChecker:
    """Checks optionality consistency between Go and Rust fields."""

    @property
    def name(self) -> str:
        return "optionality"

    def check(
        self,
        go_struct: StructInfo,
        rust_struct: StructInfo,
    ) -> CheckResult:
        """Check optionality consistency for matched fields.

        Args:
            go_struct: Go struct definition
            rust_struct: Rust struct definition

        Returns:
            CheckResult with optionality mismatch issues
        """
        result = CheckResult(
            checker_name=self.name,
            struct_name=go_struct.name,
        )

        # Build Rust field lookup
        rust_by_json = {f.json_name: f for f in rust_struct.fields if f.json_name}
        rust_by_name = {f.name: f for f in rust_struct.fields}

        # Check each Go field
        for go_field in go_struct.fields:
            rust_field = self._find_rust_field(
                go_field, rust_by_json, rust_by_name
            )

            if rust_field is None:
                continue  # Completeness checker handles missing fields

            issue = self._check_optionality(go_field, rust_field)
            if issue:
                result.issues.append(issue)

        return result

    def _find_rust_field(
        self,
        go_field: FieldInfo,
        rust_by_json: dict[str, FieldInfo],
        rust_by_name: dict[str, FieldInfo],
    ) -> FieldInfo | None:
        """Find matching Rust field."""
        if go_field.json_name and go_field.json_name in rust_by_json:
            return rust_by_json[go_field.json_name]

        expected_name = camel_to_snake(go_field.name)
        if expected_name in rust_by_name:
            return rust_by_name[expected_name]

        for name, field in rust_by_name.items():
            if normalize_name(name) == expected_name:
                return field

        return None

    def _check_optionality(
        self,
        go_field: FieldInfo,
        rust_field: FieldInfo,
    ) -> CheckIssue | None:
        """Check optionality consistency.

        Go optional: pointer (*T) or omitempty tag
        Rust optional: Option<T> or skip_serializing_if

        Args:
            go_field: Go field
            rust_field: Rust field

        Returns:
            CheckIssue if mismatch, None otherwise
        """
        go_optional = go_field.is_optional
        rust_optional = rust_field.is_optional

        # Both match - OK
        if go_optional == rust_optional:
            return None

        # Go required but Rust optional - WARNING (Rust is more permissive)
        if not go_optional and rust_optional:
            return CheckIssue(
                severity=Severity.WARNING,
                message=f"Go field is required but Rust is optional",
                go_field=go_field,
                rust_field=rust_field,
                suggestion="Consider removing Option<> if field is always present",
            )

        # Go optional but Rust required - ERROR (will fail deserialize on missing)
        if go_optional and not rust_optional:
            return CheckIssue(
                severity=Severity.ERROR,
                message=f"Go field is optional but Rust is required",
                go_field=go_field,
                rust_field=rust_field,
                suggestion=self._suggest_optional(rust_field),
            )

        return None

    def _suggest_optional(self, rust_field: FieldInfo) -> str:
        """Suggest how to make Rust field optional."""
        if rust_field.is_array:
            return '#[serde(default, skip_serializing_if = "Vec::is_empty")]'
        elif rust_field.is_map:
            return '#[serde(default, skip_serializing_if = "BTreeMap::is_empty")]'
        else:
            return f"Change type to Option<{rust_field.type_str}> with #[serde(default, skip_serializing_if = \"Option::is_none\")]"
