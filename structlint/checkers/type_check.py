"""Type consistency checker.

Checks that Go field types correctly map to Rust types.
"""

from structlint.models import FieldInfo, StructInfo
from structlint.checkers.base import CheckResult, CheckIssue, Severity
from structlint.naming import camel_to_snake, normalize_name
from structlint.type_mapping import (
    PRIMITIVE_MAP,
    normalize_go_type,
    normalize_rust_type,
)


class TypeChecker:
    """Checks type consistency between Go and Rust fields."""

    @property
    def name(self) -> str:
        return "type_check"

    def check(
        self,
        go_struct: StructInfo,
        rust_struct: StructInfo,
    ) -> CheckResult:
        """Check type consistency for matched fields.

        Args:
            go_struct: Go struct definition
            rust_struct: Rust struct definition

        Returns:
            CheckResult with type mismatch issues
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

            issues = self._check_type(go_field, rust_field)
            result.issues.extend(issues)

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

        # Try normalized
        for name, field in rust_by_name.items():
            if normalize_name(name) == expected_name:
                return field

        return None

    def _check_type(
        self,
        go_field: FieldInfo,
        rust_field: FieldInfo,
    ) -> list[CheckIssue]:
        """Check type consistency between matched fields.

        Args:
            go_field: Go field
            rust_field: Rust field

        Returns:
            List of type-related issues
        """
        issues: list[CheckIssue] = []

        # Check container type consistency
        if go_field.is_array != rust_field.is_array:
            issues.append(CheckIssue(
                severity=Severity.ERROR,
                message=f"Array mismatch: Go {'slice' if go_field.is_array else 'single'} vs Rust {'Vec' if rust_field.is_array else 'single'}",
                go_field=go_field,
                rust_field=rust_field,
            ))
            return issues

        if go_field.is_map != rust_field.is_map:
            issues.append(CheckIssue(
                severity=Severity.ERROR,
                message=f"Map mismatch: Go {'map' if go_field.is_map else 'non-map'} vs Rust {'map' if rust_field.is_map else 'non-map'}",
                go_field=go_field,
                rust_field=rust_field,
            ))
            return issues

        # Compare base types
        go_type = self._extract_base_type(go_field)
        rust_type = self._extract_base_type(rust_field)

        if not self._types_match(go_type, rust_type):
            issues.append(CheckIssue(
                severity=Severity.ERROR,
                message=f"Type mismatch: Go '{go_type}' vs Rust '{rust_type}'",
                go_field=go_field,
                rust_field=rust_field,
                suggestion=f"Expected Rust type: {self._expected_rust_type(go_type)}",
            ))

        return issues

    def _extract_base_type(self, field: FieldInfo) -> str:
        """Extract base type from field, handling wrappers.

        For Option<T>, Vec<T>, returns T.
        """
        type_str = field.type_str

        # Handle Option<T>
        if type_str.startswith("Option<") and type_str.endswith(">"):
            type_str = type_str[7:-1]

        # Handle Vec<T>
        if type_str.startswith("Vec<") and type_str.endswith(">"):
            type_str = type_str[4:-1]

        # For Go slices, use inner_type
        if field.inner_type:
            type_str = field.inner_type

        # Normalize
        if "::" in type_str:
            type_str = type_str.rsplit("::", 1)[1]
        if "." in type_str:
            type_str = type_str.rsplit(".", 1)[1]

        # Remove pointer
        if type_str.startswith("*"):
            type_str = type_str[1:]

        return type_str

    def _types_match(self, go_type: str, rust_type: str) -> bool:
        """Check if Go and Rust types are equivalent.

        Args:
            go_type: Normalized Go type
            rust_type: Normalized Rust type

        Returns:
            True if types match
        """
        # Direct match
        if go_type.lower() == rust_type.lower():
            return True

        # Primitive mapping
        expected_rust = PRIMITIVE_MAP.get(go_type)
        if expected_rust and expected_rust == rust_type:
            return True

        # K8s type aliases
        k8s_aliases = {
            "Time": {"Timestamp", "DateTime", "Time"},
            "Duration": {"Duration"},
            "Quantity": {"Quantity", "ResourceQuantity"},
            "IntOrString": {"IntOrString"},
            "RawExtension": {"RawExtension", "Value"},
        }

        for canonical, aliases in k8s_aliases.items():
            if go_type in aliases or go_type == canonical:
                if rust_type in aliases or rust_type == canonical:
                    return True

        return False

    def _expected_rust_type(self, go_type: str) -> str:
        """Get expected Rust type for Go type."""
        if go_type in PRIMITIVE_MAP:
            return PRIMITIVE_MAP[go_type]
        return go_type
