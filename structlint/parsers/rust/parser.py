"""Rust struct parser using tree-sitter."""

import tree_sitter_rust as ts_rust
from tree_sitter import Language, Parser, Node

from structlint.models import FieldInfo, StructInfo
from structlint.parsers.rust.serde import (
    parse_serde_struct_attrs,
    parse_serde_field_attrs,
    compute_json_name,
    SerdeStructInfo,
)
from structlint.parsers.rust.types import parse_rust_type


class RustParser:
    """Parser for Rust struct definitions using tree-sitter."""

    def __init__(self) -> None:
        """Initialize the Rust parser."""
        self._language = Language(ts_rust.language())
        self._parser = Parser(self._language)

    def parse_file(self, file_path: str) -> list[StructInfo]:
        """Parse a Rust source file and extract struct definitions.

        Args:
            file_path: Path to the Rust source file.

        Returns:
            List of StructInfo for each struct found.
        """
        with open(file_path, "r", encoding="utf-8") as f:
            code = f.read()
        return self.parse_code(code, file_path)

    def parse_code(
        self, code: str, file_path: str = "<string>"
    ) -> list[StructInfo]:
        """Parse Rust source code and extract struct definitions.

        Args:
            code: Rust source code string.
            file_path: Optional file path for metadata.

        Returns:
            List of StructInfo for each struct found.
        """
        tree = self._parser.parse(bytes(code, "utf-8"))
        structs: list[StructInfo] = []

        for node in self._walk(tree.root_node):
            if node.type == "struct_item":
                struct_info = self._parse_struct_item(node, file_path, code)
                if struct_info:
                    structs.append(struct_info)

        return structs

    def _walk(self, node: Node):
        """Walk the AST tree yielding all nodes."""
        yield node
        for child in node.children:
            yield from self._walk(child)

    def _parse_struct_item(
        self, node: Node, file_path: str, code: str
    ) -> StructInfo | None:
        """Parse a struct_item node.

        Args:
            node: tree-sitter node of type 'struct_item'.
            file_path: Source file path.
            code: Full source code (for extracting attributes).

        Returns:
            StructInfo if this is a valid struct, None otherwise.
        """
        # Get struct name
        name_node = self._find_child(node, "type_identifier")
        if not name_node:
            return None
        struct_name = self._node_text(name_node)

        # Get struct-level attributes
        attrs_str = self._get_preceding_attributes(node, code)
        serde_struct = parse_serde_struct_attrs(attrs_str)

        # Get field_declaration_list
        field_list = self._find_child(node, "field_declaration_list")
        if not field_list:
            # Could be a unit struct or tuple struct, skip
            return None

        # Parse fields
        fields = self._parse_fields(field_list, serde_struct)

        # Get doc comment
        doc_comment = self._extract_doc_comment(node, code)

        return StructInfo(
            name=struct_name,
            fields=fields,
            source_file=file_path,
            line_number=node.start_point[0] + 1,
            doc_comment=doc_comment,
        )

    def _parse_fields(
        self, field_list: Node, serde_struct: SerdeStructInfo
    ) -> list[FieldInfo]:
        """Parse fields from a field_declaration_list node.

        Args:
            field_list: tree-sitter node of type 'field_declaration_list'.
            serde_struct: Parsed struct-level serde attributes.

        Returns:
            List of FieldInfo for each field.
        """
        fields: list[FieldInfo] = []

        # Collect attribute_item nodes that precede each field_declaration
        pending_attrs: list[str] = []

        for child in field_list.children:
            if child.type == "attribute_item":
                # Accumulate attributes until we see a field_declaration
                pending_attrs.append(self._node_text(child))
            elif child.type == "field_declaration":
                # Pass accumulated attributes to field parser
                attrs_str = " ".join(pending_attrs)
                field_info = self._parse_field_declaration(
                    child, serde_struct, attrs_str
                )
                if field_info:
                    fields.append(field_info)
                # Reset for next field
                pending_attrs = []

        return fields

    def _parse_field_declaration(
        self, node: Node, serde_struct: SerdeStructInfo, attrs_str: str
    ) -> FieldInfo | None:
        """Parse a single field declaration.

        Args:
            node: tree-sitter node of type 'field_declaration'.
            serde_struct: Parsed struct-level serde attributes.
            attrs_str: Pre-collected attribute string for this field.

        Returns:
            FieldInfo or None if parsing fails or field should be skipped.
        """
        # Get field name
        name_node = self._find_child(node, "field_identifier")
        if not name_node:
            return None
        field_name = self._node_text(name_node)

        # Get type
        type_node = self._find_type_node(node)
        if not type_node:
            return None
        type_str = self._node_text(type_node)

        # Parse serde attributes
        serde_field = parse_serde_field_attrs(attrs_str)

        # Skip fields marked with #[serde(skip)]
        if serde_field.skip:
            return None

        # Parse type information
        type_info = parse_rust_type(type_str)

        # Compute JSON name
        json_name = compute_json_name(field_name, serde_field, serde_struct)

        # Determine if optional
        is_optional = (
            type_info.is_option
            or serde_field.is_optional
            or serde_field.is_optional_vec
            or serde_field.is_optional_map
        )

        return FieldInfo(
            name=field_name,
            type_str=type_str,
            json_name=json_name,
            is_optional=is_optional,
            is_pointer=False,  # Rust doesn't have pointers like Go
            is_array=type_info.is_vec,
            is_map=type_info.is_map,
            inner_type=type_info.inner_type or type_info.map_value_type,
            line_number=node.start_point[0] + 1,
        )

    def _find_child(self, node: Node, type_name: str) -> Node | None:
        """Find first child node of given type."""
        for child in node.children:
            if child.type == type_name:
                return child
        return None

    def _find_type_node(self, field_node: Node) -> Node | None:
        """Find the type node in a field declaration.

        Type can be various node types in Rust.
        """
        type_kinds = {
            "type_identifier",
            "generic_type",
            "scoped_type_identifier",
            "reference_type",
            "array_type",
            "tuple_type",
            "primitive_type",
        }
        for child in field_node.children:
            if child.type in type_kinds:
                return child
        return None

    def _node_text(self, node: Node) -> str:
        """Get text content of a node."""
        return node.text.decode("utf-8") if node and node.text else ""

    def _get_preceding_attributes(self, node: Node, code: str) -> str:
        """Get attributes preceding a struct definition.

        Args:
            node: Struct node.
            code: Full source code.

        Returns:
            Concatenated attribute strings.
        """
        # Find attribute nodes that are siblings before the struct
        attrs: list[str] = []
        if node.parent:
            for sibling in node.parent.children:
                if sibling == node:
                    break
                if sibling.type == "attribute_item":
                    attrs.append(self._node_text(sibling))

        # Also check for attributes as direct children (sometimes tree-sitter structures it this way)
        for child in node.children:
            if child.type == "attribute_item":
                attrs.append(self._node_text(child))

        return " ".join(attrs)

    def _extract_doc_comment(self, node: Node, code: str) -> str | None:
        """Extract doc comment for a struct.

        Args:
            node: Struct node.
            code: Full source code.

        Returns:
            Doc comment string or None.
        """
        # Look for line_comment or block_comment nodes preceding the struct
        lines = code[: node.start_byte].split("\n")

        doc_lines: list[str] = []
        for line in reversed(lines):
            stripped = line.strip()
            if stripped.startswith("///"):
                doc_lines.insert(0, stripped[3:].strip())
            elif stripped.startswith("//!"):
                continue  # Module-level doc
            elif stripped.startswith("#[") or stripped.startswith("pub "):
                continue  # Attribute or visibility modifier
            elif stripped == "":
                if doc_lines:
                    break  # Empty line after doc comments
            else:
                break

        return "\n".join(doc_lines) if doc_lines else None
