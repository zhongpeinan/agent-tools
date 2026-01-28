"""Rust serde attribute parser.

Parses Rust serde attributes like:
    #[serde(rename_all = "camelCase")]
    #[serde(default, skip_serializing_if = "Option::is_none")]
    #[serde(rename = "type")]
    #[serde(flatten)]
"""

import re
from dataclasses import dataclass, field


@dataclass
class SerdeStructInfo:
    """Parsed serde attributes for a struct."""

    rename_all: str | None = None
    """rename_all strategy (e.g., "camelCase", "snake_case")."""

    deny_unknown_fields: bool = False
    """Whether to deny unknown fields during deserialization."""

    default: bool = False
    """Whether struct has #[serde(default)]."""


@dataclass
class SerdeFieldInfo:
    """Parsed serde attributes for a field."""

    rename: str | None = None
    """Explicit rename value."""

    default: bool = False
    """Whether field has #[serde(default)]."""

    skip: bool = False
    """Whether field should be skipped entirely."""

    skip_serializing: bool = False
    """Whether to skip during serialization."""

    skip_deserializing: bool = False
    """Whether to skip during deserialization."""

    skip_serializing_if: str | None = None
    """Condition function for skip_serializing_if."""

    flatten: bool = False
    """Whether field is flattened (embedded)."""

    alias: str | None = None
    """Alias for deserialization."""

    aliases: list[str] = field(default_factory=list)
    """Multiple aliases for deserialization."""

    @property
    def is_optional(self) -> bool:
        """Check if field is optional based on serde attributes."""
        if self.skip_serializing_if:
            # Common patterns for optional fields
            return any(
                pat in self.skip_serializing_if
                for pat in ["Option::is_none", "is_none"]
            )
        return False

    @property
    def is_optional_vec(self) -> bool:
        """Check if field is an optional Vec."""
        if self.skip_serializing_if:
            return any(
                pat in self.skip_serializing_if
                for pat in ["Vec::is_empty", "is_empty"]
            )
        return False

    @property
    def is_optional_map(self) -> bool:
        """Check if field is an optional map."""
        if self.skip_serializing_if:
            return any(
                pat in self.skip_serializing_if
                for pat in ["BTreeMap::is_empty", "HashMap::is_empty", "is_empty"]
            )
        return False

    @property
    def json_name(self) -> str | None:
        """Get the JSON field name (rename or alias)."""
        return self.rename or self.alias


def parse_serde_struct_attrs(attr_str: str) -> SerdeStructInfo:
    """Parse serde attributes from a struct attribute string.

    Args:
        attr_str: Full attribute string, e.g.,
            '#[serde(rename_all = "camelCase")]'

    Returns:
        SerdeStructInfo with parsed information.
    """
    info = SerdeStructInfo()

    # Extract content inside #[serde(...)]
    serde_content = _extract_serde_content(attr_str)
    if not serde_content:
        return info

    # Parse rename_all
    rename_match = re.search(r'rename_all\s*=\s*"([^"]+)"', serde_content)
    if rename_match:
        info.rename_all = rename_match.group(1)

    # Parse deny_unknown_fields
    if "deny_unknown_fields" in serde_content:
        info.deny_unknown_fields = True

    # Parse default
    if re.search(r"\bdefault\b", serde_content):
        info.default = True

    return info


def parse_serde_field_attrs(attr_str: str) -> SerdeFieldInfo:
    """Parse serde attributes from a field attribute string.

    Args:
        attr_str: Full attribute string, possibly multiple lines, e.g.,
            '#[serde(default, skip_serializing_if = "Option::is_none")]'

    Returns:
        SerdeFieldInfo with parsed information.
    """
    info = SerdeFieldInfo()

    # Extract content inside #[serde(...)]
    serde_content = _extract_serde_content(attr_str)
    if not serde_content:
        return info

    # Parse rename
    rename_match = re.search(r'rename\s*=\s*"([^"]+)"', serde_content)
    if rename_match:
        info.rename = rename_match.group(1)

    # Parse skip_serializing_if
    skip_if_match = re.search(r'skip_serializing_if\s*=\s*"([^"]+)"', serde_content)
    if skip_if_match:
        info.skip_serializing_if = skip_if_match.group(1)

    # Parse default (but not default = "...")
    if re.search(r"\bdefault\b(?!\s*=)", serde_content):
        info.default = True

    # Parse skip
    if re.search(r"\bskip\b(?!_)", serde_content):
        info.skip = True

    # Parse skip_serializing
    if "skip_serializing" in serde_content and "skip_serializing_if" not in serde_content:
        info.skip_serializing = True

    # Parse skip_deserializing
    if "skip_deserializing" in serde_content:
        info.skip_deserializing = True

    # Parse flatten
    if "flatten" in serde_content:
        info.flatten = True

    # Parse alias
    alias_match = re.search(r'alias\s*=\s*"([^"]+)"', serde_content)
    if alias_match:
        info.alias = alias_match.group(1)

    return info


def _extract_serde_content(attr_str: str) -> str | None:
    """Extract content from #[serde(...)] attribute.

    Args:
        attr_str: Attribute string possibly containing serde attribute.

    Returns:
        Content inside serde parentheses, or None if not found.
    """
    # Handle multi-line attributes
    attr_str = attr_str.replace("\n", " ")

    # Match #[serde(...)] - handle nested parentheses
    match = re.search(r"#\[serde\((.+?)\)\]", attr_str)
    if match:
        return match.group(1)

    return None


def compute_json_name(
    field_name: str,
    serde_field: SerdeFieldInfo,
    serde_struct: SerdeStructInfo | None = None,
) -> str:
    """Compute the JSON field name based on serde attributes.

    Args:
        field_name: Original Rust field name.
        serde_field: Parsed field serde attributes.
        serde_struct: Parsed struct serde attributes (optional).

    Returns:
        JSON field name.
    """
    # Explicit rename takes precedence
    if serde_field.rename:
        return serde_field.rename

    # Apply struct-level rename_all
    if serde_struct and serde_struct.rename_all:
        return _apply_rename_all(field_name, serde_struct.rename_all)

    # Default: use field name as-is
    return field_name


def _apply_rename_all(name: str, strategy: str) -> str:
    """Apply rename_all strategy to a field name.

    Args:
        name: Original field name (usually snake_case in Rust).
        strategy: Rename strategy (e.g., "camelCase").

    Returns:
        Transformed field name.
    """
    if strategy == "camelCase":
        return _to_camel_case(name)
    elif strategy == "PascalCase":
        return _to_pascal_case(name)
    elif strategy == "snake_case":
        return name  # Rust default is already snake_case
    elif strategy == "SCREAMING_SNAKE_CASE":
        return name.upper()
    elif strategy == "kebab-case":
        return name.replace("_", "-")
    elif strategy == "SCREAMING-KEBAB-CASE":
        return name.upper().replace("_", "-")
    else:
        return name


def _to_camel_case(snake_str: str) -> str:
    """Convert snake_case to camelCase."""
    components = snake_str.split("_")
    return components[0] + "".join(x.title() for x in components[1:])


def _to_pascal_case(snake_str: str) -> str:
    """Convert snake_case to PascalCase."""
    return "".join(x.title() for x in snake_str.split("_"))
