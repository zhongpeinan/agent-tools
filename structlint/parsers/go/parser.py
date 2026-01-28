"""Go struct parser using tree-sitter."""

import tree_sitter_go as ts_go
from tree_sitter import Language, Parser, Node

from structlint.models import FieldInfo, StructInfo
from structlint.parsers.go.tag import extract_json_info
from structlint.parsers.go.types import parse_go_type, is_optional_type


class GoParser:
    """Parser for Go struct definitions using tree-sitter."""

    def __init__(self) -> None:
        """Initialize the Go parser."""
        self._language = Language(ts_go.language())
        self._parser = Parser(self._language)

    def parse_file(self, file_path: str) -> list[StructInfo]:
        """Parse a Go source file and extract struct definitions.

        Args:
            file_path: Path to the Go source file.

        Returns:
            List of StructInfo for each struct found.
        """
        with open(file_path, "r", encoding="utf-8") as f:
            code = f.read()
        return self.parse_code(code, file_path)

    def parse_code(
        self, code: str, file_path: str = "<string>"
    ) -> list[StructInfo]:
        """Parse Go source code and extract struct definitions.

        Args:
            code: Go source code string.
            file_path: Optional file path for metadata.

        Returns:
            List of StructInfo for each struct found.
        """
        tree = self._parser.parse(bytes(code, "utf-8"))
        structs: list[StructInfo] = []

        for node in self._walk(tree.root_node):
            if node.type == "type_declaration":
                struct_info = self._parse_type_declaration(node, file_path)
                if struct_info:
                    structs.append(struct_info)

        return structs

    def _walk(self, node: Node):
        """Walk the AST tree yielding all nodes."""
        yield node
        for child in node.children:
            yield from self._walk(child)

    def _parse_type_declaration(
        self, node: Node, file_path: str
    ) -> StructInfo | None:
        """Parse a type declaration node.

        Args:
            node: tree-sitter node of type 'type_declaration'.
            file_path: Source file path.

        Returns:
            StructInfo if this is a struct type, None otherwise.
        """
        # Find type_spec child
        type_spec = self._find_child(node, "type_spec")
        if not type_spec:
            return None

        # Get struct name
        name_node = self._find_child(type_spec, "type_identifier")
        if not name_node:
            return None
        struct_name = self._node_text(name_node)

        # Get struct type
        struct_type = self._find_child(type_spec, "struct_type")
        if not struct_type:
            return None

        # Parse fields
        fields = self._parse_struct_fields(struct_type)

        return StructInfo(
            name=struct_name,
            fields=fields,
            source_file=file_path,
            line_number=node.start_point[0] + 1,
        )

    def _parse_struct_fields(self, struct_node: Node) -> list[FieldInfo]:
        """Parse fields from a struct_type node.

        Args:
            struct_node: tree-sitter node of type 'struct_type'.

        Returns:
            List of FieldInfo for each field.
        """
        fields: list[FieldInfo] = []

        field_list = self._find_child(struct_node, "field_declaration_list")
        if not field_list:
            return fields

        for child in field_list.children:
            if child.type == "field_declaration":
                field_info = self._parse_field_declaration(child)
                if field_info:
                    fields.append(field_info)

        return fields

    def _parse_field_declaration(self, node: Node) -> FieldInfo | None:
        """Parse a single field declaration.

        Args:
            node: tree-sitter node of type 'field_declaration'.

        Returns:
            FieldInfo or None if parsing fails.
        """
        # Get field name (may be missing for embedded types)
        name_node = self._find_child(node, "field_identifier")
        field_name = self._node_text(name_node) if name_node else ""

        # Get type - could be various type nodes
        type_node = self._find_type_node(node)
        if not type_node:
            return None
        type_str = self._node_text(type_node)

        # Handle embedded struct (no name, just type)
        if not field_name:
            # Use type as name for embedded structs
            type_info = parse_go_type(type_str)
            field_name = type_info.base_type

        # Get tag if present
        tag_node = self._find_child(node, "raw_string_literal")
        tag_str = self._node_text(tag_node) if tag_node else ""

        # Parse type and tag
        type_info = parse_go_type(type_str)
        json_info = extract_json_info(tag_str)

        # Skip fields marked with json:"-"
        if json_info.skip:
            return None

        return FieldInfo(
            name=field_name,
            type_str=type_str,
            json_name=json_info.name,
            is_optional=is_optional_type(type_info, json_info.omitempty),
            is_pointer=type_info.is_pointer,
            is_array=type_info.is_slice or type_info.is_array,
            is_map=type_info.is_map,
            inner_type=type_info.element_type or type_info.map_value_type,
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

        Type can be various node types: type_identifier, pointer_type,
        slice_type, map_type, qualified_type, etc.
        """
        type_kinds = {
            "type_identifier",
            "pointer_type",
            "slice_type",
            "array_type",
            "map_type",
            "qualified_type",
            "struct_type",
            "interface_type",
        }
        for child in field_node.children:
            if child.type in type_kinds:
                return child
        return None

    def _node_text(self, node: Node) -> str:
        """Get text content of a node."""
        return node.text.decode("utf-8") if node and node.text else ""
