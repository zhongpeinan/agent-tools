"""Field completeness checker.

Checks that all Go fields are present in Rust struct.
"""

from structlint.models import FieldInfo, StructInfo
from structlint.checkers.base import CheckResult, CheckIssue, Severity
from structlint.naming import camel_to_snake, normalize_name


class CompletenessChecker:
    """Checks for missing fields between Go and Rust structs."""

    @property
    def name(self) -> str:
        return "completeness"

    def check(
        self,
        go_struct: StructInfo,
        rust_struct: StructInfo,
    ) -> CheckResult:
        """Check that all Go fields exist in Rust.

        Args:
            go_struct: Go struct definition
            rust_struct: Rust struct definition

        Returns:
            CheckResult with missing field issues
        """
        result = CheckResult(
            checker_name=self.name,
            struct_name=go_struct.name,
        )

        # Build Rust field lookup
        rust_by_json = self._build_json_lookup(rust_struct.fields)
        rust_by_name = self._build_name_lookup(rust_struct.fields)

        # Check each Go field
        for go_field in go_struct.fields:
            rust_field = self._find_rust_field(
                go_field, rust_by_json, rust_by_name
            )

            if rust_field is None:
                result.issues.append(CheckIssue(
                    severity=Severity.ERROR,
                    message=f"Field '{go_field.name}' missing in Rust",
                    go_field=go_field,
                    suggestion=self._suggest_field(go_field),
                ))

        return result

    def _build_json_lookup(
        self, fields: list[FieldInfo]
    ) -> dict[str, FieldInfo]:
        """Build lookup dict by JSON name."""
        lookup: dict[str, FieldInfo] = {}
        for f in fields:
            if f.json_name:
                lookup[f.json_name] = f
        return lookup

    def _build_name_lookup(
        self, fields: list[FieldInfo]
    ) -> dict[str, FieldInfo]:
        """Build lookup dict by field name (snake_case)."""
        lookup: dict[str, FieldInfo] = {}
        for f in fields:
            lookup[f.name] = f
            # Also add normalized name
            normalized = normalize_name(f.name)
            if normalized != f.name:
                lookup[normalized] = f
        return lookup

    def _find_rust_field(
        self,
        go_field: FieldInfo,
        rust_by_json: dict[str, FieldInfo],
        rust_by_name: dict[str, FieldInfo],
    ) -> FieldInfo | None:
        """Find matching Rust field for a Go field.

        Args:
            go_field: Go field to find
            rust_by_json: Rust fields by JSON name
            rust_by_name: Rust fields by field name

        Returns:
            Matching Rust field or None
        """
        # Try JSON name first
        if go_field.json_name and go_field.json_name in rust_by_json:
            return rust_by_json[go_field.json_name]

        # Try converted field name
        expected_name = camel_to_snake(go_field.name)
        if expected_name in rust_by_name:
            return rust_by_name[expected_name]

        return None

    def _suggest_field(self, go_field: FieldInfo) -> str:
        """Generate suggestion for adding missing field.

        Args:
            go_field: Missing Go field

        Returns:
            Suggested Rust field definition
        """
        rust_name = camel_to_snake(go_field.name)
        json_name = go_field.json_name or rust_name

        # Determine Rust type
        rust_type = self._suggest_type(go_field)

        if go_field.is_optional:
            return f'#[serde(default, skip_serializing_if = "Option::is_none")]\npub {rust_name}: Option<{rust_type}>,'
        elif go_field.is_array:
            return f'#[serde(default, skip_serializing_if = "Vec::is_empty")]\npub {rust_name}: Vec<{rust_type}>,'
        else:
            return f"pub {rust_name}: {rust_type},"

    def _suggest_type(self, go_field: FieldInfo) -> str:
        """Suggest Rust type for Go field."""
        from structlint.type_mapping import PRIMITIVE_MAP, normalize_go_type

        go_type = normalize_go_type(go_field.type_str)

        # Check primitives
        if go_type in PRIMITIVE_MAP:
            return PRIMITIVE_MAP[go_type]

        # Use inner_type for arrays
        if go_field.is_array and go_field.inner_type:
            inner = normalize_go_type(go_field.inner_type)
            if inner in PRIMITIVE_MAP:
                return PRIMITIVE_MAP[inner]
            return inner

        return go_type
