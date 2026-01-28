"""Rust type string parser.

Parses Rust type strings like:
    - String, i64, bool
    - Option<String>
    - Vec<Container>
    - BTreeMap<String, String>
    - Box<Container>
"""

import re
from dataclasses import dataclass


@dataclass
class RustTypeInfo:
    """Parsed Rust type information."""

    raw: str
    """Original type string."""

    base_type: str
    """Base type name without generics."""

    is_option: bool = False
    """Whether type is Option<T>."""

    is_vec: bool = False
    """Whether type is Vec<T>."""

    is_box: bool = False
    """Whether type is Box<T>."""

    is_map: bool = False
    """Whether type is BTreeMap<K, V> or HashMap<K, V>."""

    map_key_type: str | None = None
    """Map key type if is_map."""

    map_value_type: str | None = None
    """Map value type if is_map."""

    inner_type: str | None = None
    """Inner type for Option/Vec/Box."""

    module_path: str | None = None
    """Module path if qualified (e.g., 'crate::core::v1' in 'crate::core::v1::Container')."""


def parse_rust_type(type_str: str) -> RustTypeInfo:
    """Parse a Rust type string into structured information.

    Args:
        type_str: Rust type string, e.g., "Option<Vec<Container>>"

    Returns:
        RustTypeInfo with parsed type information.
    """
    type_str = type_str.strip()
    info = RustTypeInfo(raw=type_str, base_type=type_str)

    # Handle Option<T>
    if type_str.startswith("Option<") and type_str.endswith(">"):
        info.is_option = True
        inner = _extract_generic_inner(type_str, "Option")
        info.inner_type = inner
        inner_info = parse_rust_type(inner)
        info.base_type = inner_info.base_type
        info.module_path = inner_info.module_path
        # Propagate vec/map info
        info.is_vec = inner_info.is_vec
        info.is_map = inner_info.is_map
        info.map_key_type = inner_info.map_key_type
        info.map_value_type = inner_info.map_value_type
        return info

    # Handle Vec<T>
    if type_str.startswith("Vec<") and type_str.endswith(">"):
        info.is_vec = True
        inner = _extract_generic_inner(type_str, "Vec")
        info.inner_type = inner
        inner_info = parse_rust_type(inner)
        info.base_type = inner_info.base_type
        info.module_path = inner_info.module_path
        return info

    # Handle Box<T>
    if type_str.startswith("Box<") and type_str.endswith(">"):
        info.is_box = True
        inner = _extract_generic_inner(type_str, "Box")
        info.inner_type = inner
        inner_info = parse_rust_type(inner)
        info.base_type = inner_info.base_type
        info.module_path = inner_info.module_path
        return info

    # Handle BTreeMap<K, V> or HashMap<K, V>
    map_match = re.match(r"(BTreeMap|HashMap)<(.+)>$", type_str)
    if map_match:
        info.is_map = True
        info.base_type = map_match.group(1)
        kv_str = map_match.group(2)
        key_type, value_type = _split_map_types(kv_str)
        info.map_key_type = key_type
        info.map_value_type = value_type
        return info

    # Handle qualified type (module::Type)
    if "::" in type_str:
        parts = type_str.rsplit("::", 1)
        info.module_path = parts[0]
        info.base_type = parts[1]
        return info

    # Simple type
    info.base_type = type_str
    return info


def _extract_generic_inner(type_str: str, wrapper: str) -> str:
    """Extract inner type from generic wrapper.

    Args:
        type_str: Full type string, e.g., "Option<Vec<i32>>"
        wrapper: Wrapper name, e.g., "Option"

    Returns:
        Inner type string, e.g., "Vec<i32>"
    """
    # Skip wrapper name and opening <
    start = len(wrapper) + 1
    # Remove trailing >
    end = len(type_str) - 1
    return type_str[start:end].strip()


def _split_map_types(kv_str: str) -> tuple[str, str]:
    """Split map key-value type string.

    Handles nested generics like "String, Vec<Container>".

    Args:
        kv_str: Key-value string from map generic, e.g., "String, String"

    Returns:
        Tuple of (key_type, value_type).
    """
    depth = 0
    for i, char in enumerate(kv_str):
        if char == "<":
            depth += 1
        elif char == ">":
            depth -= 1
        elif char == "," and depth == 0:
            key = kv_str[:i].strip()
            value = kv_str[i + 1 :].strip()
            return key, value

    # Fallback: simple split
    parts = kv_str.split(",", 1)
    return parts[0].strip(), parts[1].strip() if len(parts) > 1 else ""


def is_optional_field(type_info: RustTypeInfo, has_skip_none: bool) -> bool:
    """Determine if a Rust field is optional.

    A field is optional if:
    - Its type is Option<T>, OR
    - It has skip_serializing_if = "Option::is_none"

    Args:
        type_info: Parsed type information.
        has_skip_none: Whether field has skip_serializing_if for Option::is_none.

    Returns:
        True if field is optional.
    """
    return type_info.is_option or has_skip_none
