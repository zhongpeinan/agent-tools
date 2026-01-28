"""Name conversion between Go and Rust naming conventions.

Go uses CamelCase (e.g., NodeSelector, TerminationGracePeriodSeconds)
Rust uses snake_case (e.g., node_selector, termination_grace_period_seconds)
"""

import re


def camel_to_snake(name: str) -> str:
    """Convert CamelCase to snake_case.

    Args:
        name: CamelCase name (e.g., "NodeSelector")

    Returns:
        snake_case name (e.g., "node_selector")

    Examples:
        >>> camel_to_snake("NodeSelector")
        'node_selector'
        >>> camel_to_snake("TerminationGracePeriodSeconds")
        'termination_grace_period_seconds'
        >>> camel_to_snake("DNSPolicy")
        'dns_policy'
        >>> camel_to_snake("hostIPC")
        'host_ipc'
    """
    # Handle consecutive uppercase letters (e.g., DNS -> dns)
    s1 = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", name)
    # Handle transition from lowercase to uppercase
    s2 = re.sub(r"([a-z\d])([A-Z])", r"\1_\2", s1)
    return s2.lower()


def snake_to_camel(name: str) -> str:
    """Convert snake_case to CamelCase.

    Args:
        name: snake_case name (e.g., "node_selector")

    Returns:
        CamelCase name (e.g., "NodeSelector")

    Examples:
        >>> snake_to_camel("node_selector")
        'NodeSelector'
        >>> snake_to_camel("termination_grace_period_seconds")
        'TerminationGracePeriodSeconds'
    """
    return "".join(word.title() for word in name.split("_"))


def snake_to_lower_camel(name: str) -> str:
    """Convert snake_case to lowerCamelCase (for JSON).

    Args:
        name: snake_case name (e.g., "node_selector")

    Returns:
        lowerCamelCase name (e.g., "nodeSelector")

    Examples:
        >>> snake_to_lower_camel("node_selector")
        'nodeSelector'
    """
    words = name.split("_")
    if not words:
        return name
    return words[0] + "".join(word.title() for word in words[1:])


def normalize_name(name: str) -> str:
    """Normalize a field name for comparison.

    Handles:
    - Trailing underscores (type_ -> type)
    - Case normalization

    Args:
        name: Field name

    Returns:
        Normalized name for comparison
    """
    # Remove trailing underscore (Rust keyword escaping)
    if name.endswith("_") and not name.endswith("__"):
        name = name[:-1]
    return name.lower()


def names_match(go_name: str, rust_name: str) -> bool:
    """Check if Go and Rust field names match.

    Compares using multiple strategies:
    1. Direct match (same name)
    2. CamelCase to snake_case conversion
    3. Normalized comparison

    Args:
        go_name: Go field name (CamelCase)
        rust_name: Rust field name (snake_case)

    Returns:
        True if names are considered equivalent
    """
    # Direct match
    if go_name == rust_name:
        return True

    # Convert Go name to snake_case and compare
    if camel_to_snake(go_name) == rust_name:
        return True

    # Handle trailing underscore in Rust (keyword escaping)
    rust_normalized = rust_name.rstrip("_") if rust_name.endswith("_") else rust_name
    if camel_to_snake(go_name) == rust_normalized:
        return True

    return False
