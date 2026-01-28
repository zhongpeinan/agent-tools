"""Field matching between Go and Rust structs.

Matches fields by JSON name or converted field name.
"""

from dataclasses import dataclass

from structlint.models import FieldInfo
from structlint.naming import camel_to_snake, normalize_name


@dataclass
class FieldMatch:
    """Result of matching a Go field to a Rust field."""

    go_field: FieldInfo
    """The Go field."""

    rust_field: FieldInfo | None
    """The matched Rust field, or None if not found."""

    match_type: str
    """How the match was found: 'json', 'name', 'none'."""


def match_by_json_name(
    go_field: FieldInfo,
    rust_fields: dict[str, FieldInfo],
) -> FieldInfo | None:
    """Try to match Go field to Rust field by JSON name.

    Args:
        go_field: Go field to match
        rust_fields: Dict of Rust fields keyed by json_name

    Returns:
        Matched Rust field or None
    """
    if go_field.json_name and go_field.json_name in rust_fields:
        return rust_fields[go_field.json_name]
    return None


def match_by_field_name(
    go_field: FieldInfo,
    rust_fields: dict[str, FieldInfo],
) -> FieldInfo | None:
    """Try to match Go field to Rust field by converted name.

    Args:
        go_field: Go field to match
        rust_fields: Dict of Rust fields keyed by field name

    Returns:
        Matched Rust field or None
    """
    # Convert Go CamelCase to snake_case
    expected_rust_name = camel_to_snake(go_field.name)

    if expected_rust_name in rust_fields:
        return rust_fields[expected_rust_name]

    # Try with trailing underscore removed (Rust keyword escaping)
    for rust_name, rust_field in rust_fields.items():
        normalized = normalize_name(rust_name)
        if normalized == expected_rust_name:
            return rust_field

    return None


def match_fields(
    go_fields: list[FieldInfo],
    rust_fields: list[FieldInfo],
) -> tuple[list[FieldMatch], list[FieldInfo]]:
    """Match Go fields to Rust fields.

    Uses two-phase matching:
    1. First try to match by JSON name
    2. Then try to match by converted field name

    Args:
        go_fields: List of Go fields
        rust_fields: List of Rust fields

    Returns:
        Tuple of:
        - List of FieldMatch for each Go field
        - List of unmatched Rust fields (extra in Rust)
    """
    # Build lookup dicts
    rust_by_json: dict[str, FieldInfo] = {}
    rust_by_name: dict[str, FieldInfo] = {}

    for rf in rust_fields:
        if rf.json_name:
            rust_by_json[rf.json_name] = rf
        rust_by_name[rf.name] = rf

    # Track which Rust fields have been matched
    matched_rust: set[str] = set()
    matches: list[FieldMatch] = []

    for go_field in go_fields:
        rust_field = None
        match_type = "none"

        # Try JSON name first
        rust_field = match_by_json_name(go_field, rust_by_json)
        if rust_field:
            match_type = "json"
            matched_rust.add(rust_field.name)
        else:
            # Try field name conversion
            rust_field = match_by_field_name(go_field, rust_by_name)
            if rust_field and rust_field.name not in matched_rust:
                match_type = "name"
                matched_rust.add(rust_field.name)
            else:
                rust_field = None

        matches.append(FieldMatch(
            go_field=go_field,
            rust_field=rust_field,
            match_type=match_type,
        ))

    # Find unmatched Rust fields
    extra_rust = [rf for rf in rust_fields if rf.name not in matched_rust]

    return matches, extra_rust
