"""Go type string parser.

Parses Go type strings like:
    - string, int64, bool
    - *string, *int64
    - []string, []Container
    - map[string]string
    - corev1.Container (qualified types)
"""

import re
from dataclasses import dataclass


@dataclass
class GoTypeInfo:
    """Parsed Go type information."""

    raw: str
    """Original type string."""

    base_type: str
    """Base type name without modifiers."""

    is_pointer: bool = False
    """Whether type is a pointer (*T)."""

    is_slice: bool = False
    """Whether type is a slice ([]T)."""

    is_array: bool = False
    """Whether type is a fixed-size array ([n]T)."""

    is_map: bool = False
    """Whether type is a map (map[K]V)."""

    array_size: int | None = None
    """Array size if is_array, else None."""

    map_key_type: str | None = None
    """Map key type if is_map."""

    map_value_type: str | None = None
    """Map value type if is_map."""

    package: str | None = None
    """Package qualifier if present (e.g., 'corev1' in 'corev1.Container')."""

    element_type: str | None = None
    """Element type for slice/array/pointer."""


def parse_go_type(type_str: str) -> GoTypeInfo:
    """Parse a Go type string into structured information.

    Args:
        type_str: Go type string, e.g., "*[]corev1.Container"

    Returns:
        GoTypeInfo with parsed type information.
    """
    type_str = type_str.strip()
    info = GoTypeInfo(raw=type_str, base_type=type_str)

    # Handle pointer
    if type_str.startswith("*"):
        info.is_pointer = True
        inner = type_str[1:]
        inner_info = parse_go_type(inner)
        info.element_type = inner
        info.base_type = inner_info.base_type
        info.package = inner_info.package
        # Propagate slice/map info
        info.is_slice = inner_info.is_slice
        info.is_map = inner_info.is_map
        info.map_key_type = inner_info.map_key_type
        info.map_value_type = inner_info.map_value_type
        return info

    # Handle slice []T
    if type_str.startswith("[]"):
        info.is_slice = True
        element = type_str[2:]
        info.element_type = element
        inner_info = parse_go_type(element)
        info.base_type = inner_info.base_type
        info.package = inner_info.package
        return info

    # Handle fixed-size array [n]T
    array_match = re.match(r"\[(\d+)\](.+)", type_str)
    if array_match:
        info.is_array = True
        info.array_size = int(array_match.group(1))
        element = array_match.group(2)
        info.element_type = element
        inner_info = parse_go_type(element)
        info.base_type = inner_info.base_type
        info.package = inner_info.package
        return info

    # Handle map[K]V
    map_match = re.match(r"map\[([^\]]+)\](.+)", type_str)
    if map_match:
        info.is_map = True
        info.map_key_type = map_match.group(1)
        info.map_value_type = map_match.group(2)
        info.base_type = "map"
        return info

    # Handle qualified type (package.Type)
    if "." in type_str:
        parts = type_str.rsplit(".", 1)
        info.package = parts[0]
        info.base_type = parts[1]
        return info

    # Simple type
    info.base_type = type_str
    return info


def is_optional_type(type_info: GoTypeInfo, has_omitempty: bool) -> bool:
    """Determine if a Go type should be optional in Rust.

    A field is optional if:
    - It has omitempty tag, OR
    - It's a pointer type (can be nil)

    Args:
        type_info: Parsed type information.
        has_omitempty: Whether field has omitempty in json tag.

    Returns:
        True if field should be Option<T> in Rust.
    """
    return has_omitempty or type_info.is_pointer
