"""Go struct tag parser.

Parses Go struct field tags like:
    `json:"name,omitempty" protobuf:"bytes,1,opt,name=name"`
"""

import re
from dataclasses import dataclass


@dataclass
class JsonTagInfo:
    """Parsed JSON tag information."""

    name: str | None = None
    """JSON field name (None if '-' which means skip)."""

    omitempty: bool = False
    """Whether omitempty option is set."""

    inline: bool = False
    """Whether field is inlined (embedded struct)."""

    skip: bool = False
    """Whether field should be skipped in JSON (name is '-')."""


def parse_struct_tag(tag_str: str) -> dict[str, str]:
    """Parse a Go struct tag string into key-value pairs.

    Args:
        tag_str: Raw tag string including backticks, e.g.,
            `json:"name,omitempty" protobuf:"bytes,1"`

    Returns:
        Dictionary of tag key to value, e.g.,
            {"json": "name,omitempty", "protobuf": "bytes,1"}
    """
    # Remove surrounding backticks if present
    tag_str = tag_str.strip("`")

    result: dict[str, str] = {}

    # Pattern: key:"value"
    pattern = r'(\w+):"([^"]*)"'
    for match in re.finditer(pattern, tag_str):
        key, value = match.groups()
        result[key] = value

    return result


def parse_json_tag(json_value: str) -> JsonTagInfo:
    """Parse the value of a json struct tag.

    Args:
        json_value: Value part of json tag, e.g., "name,omitempty"

    Returns:
        JsonTagInfo with parsed information.
    """
    if not json_value:
        return JsonTagInfo()

    parts = json_value.split(",")
    name = parts[0] if parts else None

    info = JsonTagInfo()

    # Handle special name values
    if name == "-":
        info.skip = True
        info.name = None
    elif name == "":
        info.name = None
        info.inline = True
    else:
        info.name = name

    # Check for options
    options = set(parts[1:]) if len(parts) > 1 else set()
    info.omitempty = "omitempty" in options
    if "inline" in options:
        info.inline = True

    return info


def extract_json_info(tag_str: str) -> JsonTagInfo:
    """Extract JSON tag info from a full struct tag string.

    Args:
        tag_str: Full tag string, e.g.,
            `json:"name,omitempty" protobuf:"..."`

    Returns:
        JsonTagInfo with parsed information.
    """
    tags = parse_struct_tag(tag_str)
    json_value = tags.get("json", "")
    return parse_json_tag(json_value)
