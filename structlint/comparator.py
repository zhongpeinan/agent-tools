"""Struct and field comparison logic.

Compares Go and Rust struct definitions to find differences.
"""

from structlint.models import (
    FieldInfo,
    StructInfo,
    FieldDiff,
    StructDiff,
    CompareResult,
)
from structlint.matcher import match_fields
from structlint.type_mapping import types_equivalent
from structlint.naming import camel_to_snake


def compare_fields(
    go_field: FieldInfo,
    rust_field: FieldInfo,
) -> FieldDiff:
    """Compare a matched pair of Go and Rust fields.

    Args:
        go_field: Go field
        rust_field: Rust field

    Returns:
        FieldDiff with comparison result
    """
    # Check type equivalence
    type_result = types_equivalent(
        go_type=go_field.type_str,
        rust_type=rust_field.type_str,
        go_is_pointer=go_field.is_pointer,
        go_is_array=go_field.is_array,
        go_is_map=go_field.is_map,
        rust_is_option=rust_field.is_optional,
        rust_is_vec=rust_field.is_array,
        rust_is_map=rust_field.is_map,
    )

    if not type_result.equivalent:
        return FieldDiff(
            status="type_mismatch",
            go_field=go_field,
            rust_field=rust_field,
            message=type_result.message,
        )

    # Check optional consistency
    # In Go: pointer or omitempty = optional
    # In Rust: Option<T> or skip_serializing_if = optional
    # Note: This is a soft check - different optionality strategies are allowed

    return FieldDiff(
        status="match",
        go_field=go_field,
        rust_field=rust_field,
    )


def compare_structs(
    go_struct: StructInfo,
    rust_struct: StructInfo,
) -> StructDiff:
    """Compare a Go struct with its Rust counterpart.

    Args:
        go_struct: Go struct definition
        rust_struct: Rust struct definition

    Returns:
        StructDiff with all field differences
    """
    # Match fields
    matches, extra_rust = match_fields(go_struct.fields, rust_struct.fields)

    field_diffs: list[FieldDiff] = []

    # Process matched fields
    for match in matches:
        if match.rust_field is None:
            # Missing in Rust
            field_diffs.append(FieldDiff(
                status="missing_in_rust",
                go_field=match.go_field,
                rust_field=None,
                message=f"Field '{match.go_field.name}' (json: {match.go_field.json_name}) not found in Rust struct",
            ))
        else:
            # Compare the matched pair
            diff = compare_fields(match.go_field, match.rust_field)
            field_diffs.append(diff)

    # Add extra Rust fields
    for rust_field in extra_rust:
        field_diffs.append(FieldDiff(
            status="extra_in_rust",
            go_field=None,
            rust_field=rust_field,
            message=f"Field '{rust_field.name}' exists in Rust but not in Go",
        ))

    return StructDiff(
        struct_name=go_struct.name,
        go_struct=go_struct,
        rust_struct=rust_struct,
        field_diffs=field_diffs,
    )


def compare_files(
    go_structs: list[StructInfo],
    rust_structs: list[StructInfo],
    go_source: str = "",
    rust_source: str = "",
) -> CompareResult:
    """Compare structs from Go and Rust source files.

    Args:
        go_structs: List of Go struct definitions
        rust_structs: List of Rust struct definitions
        go_source: Go source file path
        rust_source: Rust source file path

    Returns:
        CompareResult with all differences
    """
    # Build lookup maps
    go_by_name: dict[str, StructInfo] = {s.name: s for s in go_structs}
    rust_by_name: dict[str, StructInfo] = {s.name: s for s in rust_structs}

    # Also try snake_case names for Rust lookup
    rust_by_snake: dict[str, StructInfo] = {}
    for s in rust_structs:
        rust_by_snake[s.name.lower()] = s

    struct_diffs: list[StructDiff] = []
    missing_structs: list[str] = []
    matched_rust: set[str] = set()

    # Compare each Go struct
    for go_struct in go_structs:
        # Try to find matching Rust struct
        rust_struct = rust_by_name.get(go_struct.name)

        if not rust_struct:
            # Try case-insensitive match
            rust_struct = rust_by_snake.get(go_struct.name.lower())

        if rust_struct:
            matched_rust.add(rust_struct.name)
            diff = compare_structs(go_struct, rust_struct)
            struct_diffs.append(diff)
        else:
            missing_structs.append(go_struct.name)

    # Find extra structs in Rust
    extra_structs = [s.name for s in rust_structs if s.name not in matched_rust]

    return CompareResult(
        go_source=go_source,
        rust_source=rust_source,
        struct_diffs=struct_diffs,
        missing_structs=missing_structs,
        extra_structs=extra_structs,
    )


class StructComparator:
    """High-level comparator for Go and Rust struct files."""

    def __init__(self) -> None:
        """Initialize comparator."""
        from structlint.parsers import GoParser, RustParser

        self.go_parser = GoParser()
        self.rust_parser = RustParser()

    def compare(
        self,
        go_file: str,
        rust_file: str,
    ) -> CompareResult:
        """Compare Go and Rust source files.

        Args:
            go_file: Path to Go source file
            rust_file: Path to Rust source file

        Returns:
            CompareResult with all differences
        """
        go_structs = self.go_parser.parse_file(go_file)
        rust_structs = self.rust_parser.parse_file(rust_file)

        return compare_files(
            go_structs=go_structs,
            rust_structs=rust_structs,
            go_source=go_file,
            rust_source=rust_file,
        )

    def compare_struct(
        self,
        go_file: str,
        rust_file: str,
        struct_name: str,
    ) -> StructDiff | None:
        """Compare a specific struct between Go and Rust files.

        Args:
            go_file: Path to Go source file
            rust_file: Path to Rust source file
            struct_name: Name of struct to compare

        Returns:
            StructDiff or None if struct not found
        """
        go_structs = self.go_parser.parse_file(go_file)
        rust_structs = self.rust_parser.parse_file(rust_file)

        go_map = {s.name: s for s in go_structs}
        rust_map = {s.name: s for s in rust_structs}

        go_struct = go_map.get(struct_name)
        rust_struct = rust_map.get(struct_name)

        if not go_struct:
            return None

        if not rust_struct:
            # Return diff showing all Go fields as missing
            return StructDiff(
                struct_name=struct_name,
                go_struct=go_struct,
                rust_struct=None,
                field_diffs=[
                    FieldDiff(
                        status="missing_in_rust",
                        go_field=f,
                        rust_field=None,
                        message=f"Field '{f.name}' not found (struct missing in Rust)",
                    )
                    for f in go_struct.fields
                ],
            )

        return compare_structs(go_struct, rust_struct)
