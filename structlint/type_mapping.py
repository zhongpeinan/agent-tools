"""Go to Rust type mapping rules.

Defines equivalence between Go types and their Rust counterparts.
"""

from dataclasses import dataclass


# Primitive type mappings: Go -> Rust
PRIMITIVE_MAP: dict[str, str] = {
    # Strings
    "string": "String",
    # Integers
    "int": "i32",
    "int8": "i8",
    "int16": "i16",
    "int32": "i32",
    "int64": "i64",
    "uint": "u32",
    "uint8": "u8",
    "uint16": "u16",
    "uint32": "u32",
    "uint64": "u64",
    # Floats
    "float32": "f32",
    "float64": "f64",
    # Boolean
    "bool": "bool",
    # Byte
    "byte": "u8",
    "rune": "char",
}

# Reverse mapping: Rust -> Go
PRIMITIVE_MAP_REVERSE: dict[str, str] = {v: k for k, v in PRIMITIVE_MAP.items()}
# Handle duplicates (int/int32 both map to i32)
PRIMITIVE_MAP_REVERSE["i32"] = "int32"
PRIMITIVE_MAP_REVERSE["u32"] = "uint32"


@dataclass
class TypeEquivalence:
    """Result of type equivalence check."""

    equivalent: bool
    """Whether types are considered equivalent."""

    go_type: str
    """Original Go type string."""

    rust_type: str
    """Original Rust type string."""

    message: str = ""
    """Explanation if not equivalent."""


def normalize_go_type(type_str: str) -> str:
    """Normalize a Go type for comparison.

    Args:
        type_str: Go type string

    Returns:
        Normalized type string
    """
    # Remove package prefix (e.g., "metav1.Time" -> "Time")
    if "." in type_str:
        type_str = type_str.rsplit(".", 1)[1]
    return type_str


def normalize_rust_type(type_str: str) -> str:
    """Normalize a Rust type for comparison.

    Args:
        type_str: Rust type string

    Returns:
        Normalized type string
    """
    # Remove module path (e.g., "crate::common::Time" -> "Time")
    if "::" in type_str:
        type_str = type_str.rsplit("::", 1)[1]
    return type_str


def go_primitive_to_rust(go_type: str) -> str | None:
    """Convert a Go primitive type to Rust equivalent.

    Args:
        go_type: Go primitive type name

    Returns:
        Rust type name, or None if not a known primitive
    """
    return PRIMITIVE_MAP.get(go_type)


def rust_primitive_to_go(rust_type: str) -> str | None:
    """Convert a Rust primitive type to Go equivalent.

    Args:
        rust_type: Rust primitive type name

    Returns:
        Go type name, or None if not a known primitive
    """
    return PRIMITIVE_MAP_REVERSE.get(rust_type)


def types_equivalent(
    go_type: str,
    rust_type: str,
    go_is_pointer: bool = False,
    go_is_array: bool = False,
    go_is_map: bool = False,
    rust_is_option: bool = False,
    rust_is_vec: bool = False,
    rust_is_map: bool = False,
) -> TypeEquivalence:
    """Check if Go and Rust types are equivalent.

    Args:
        go_type: Go type string (base type)
        rust_type: Rust type string (base type)
        go_is_pointer: Whether Go type is a pointer
        go_is_array: Whether Go type is slice/array
        go_is_map: Whether Go type is a map
        rust_is_option: Whether Rust type is Option<T>
        rust_is_vec: Whether Rust type is Vec<T>
        rust_is_map: Whether Rust type is BTreeMap/HashMap

    Returns:
        TypeEquivalence with comparison result
    """
    result = TypeEquivalence(
        equivalent=False,
        go_type=go_type,
        rust_type=rust_type,
    )

    # Normalize types
    go_normalized = normalize_go_type(go_type)
    rust_normalized = normalize_rust_type(rust_type)

    # Check container type consistency
    if go_is_array != rust_is_vec:
        result.message = f"Array mismatch: Go slice={go_is_array}, Rust Vec={rust_is_vec}"
        return result

    if go_is_map != rust_is_map:
        result.message = f"Map mismatch: Go map={go_is_map}, Rust map={rust_is_map}"
        return result

    # Check primitive equivalence
    expected_rust = go_primitive_to_rust(go_normalized)
    if expected_rust:
        if rust_normalized == expected_rust:
            result.equivalent = True
            return result
        else:
            result.message = f"Primitive mismatch: Go {go_normalized} -> expected Rust {expected_rust}, got {rust_normalized}"
            return result

    # Check reverse primitive
    expected_go = rust_primitive_to_go(rust_normalized)
    if expected_go:
        if go_normalized == expected_go:
            result.equivalent = True
            return result
        else:
            result.message = f"Primitive mismatch: Rust {rust_normalized} -> expected Go {expected_go}, got {go_normalized}"
            return result

    # For custom types, compare normalized names (case-insensitive)
    if go_normalized.lower() == rust_normalized.lower():
        result.equivalent = True
        return result

    # Special case: common K8s type renames
    k8s_type_aliases = {
        "Time": ["Timestamp", "DateTime"],
        "Duration": ["Duration"],
        "Quantity": ["Quantity", "ResourceQuantity"],
        "IntOrString": ["IntOrString"],
    }

    for canonical, aliases in k8s_type_aliases.items():
        if go_normalized == canonical or go_normalized in aliases:
            if rust_normalized == canonical or rust_normalized in aliases:
                result.equivalent = True
                return result

    result.message = f"Type name mismatch: Go {go_normalized} vs Rust {rust_normalized}"
    return result
