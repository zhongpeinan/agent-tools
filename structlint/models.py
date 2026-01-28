"""Data models for struct and field representation."""

from typing import Literal

from pydantic import BaseModel, Field


class FieldInfo(BaseModel):
    """Represents a single field in a struct."""

    name: str
    """Original field name as it appears in source."""

    type_str: str
    """Original type string (e.g., 'string', '*int64', '[]Container')."""

    json_name: str | None = None
    """JSON serialization name from tag (e.g., 'containerPort')."""

    is_optional: bool = False
    """Whether field is optional (Go: omitempty/pointer, Rust: Option)."""

    is_pointer: bool = False
    """Whether field is a pointer type (Go only)."""

    is_array: bool = False
    """Whether field is an array/slice/Vec."""

    is_map: bool = False
    """Whether field is a map type."""

    inner_type: str | None = None
    """Inner type for generics (e.g., 'Container' for '[]Container')."""

    line_number: int = 0
    """Line number in source file."""


class StructInfo(BaseModel):
    """Represents a struct definition."""

    name: str
    """Struct name."""

    fields: list[FieldInfo] = Field(default_factory=list)
    """List of fields in the struct."""

    source_file: str = ""
    """Source file path."""

    line_number: int = 0
    """Starting line number of struct definition."""

    doc_comment: str | None = None
    """Documentation comment if present."""


class FieldDiff(BaseModel):
    """Represents a difference between Go and Rust fields."""

    status: Literal["match", "missing_in_rust", "extra_in_rust", "type_mismatch"]
    """Diff status."""

    go_field: FieldInfo | None = None
    """Go field info (None if extra_in_rust)."""

    rust_field: FieldInfo | None = None
    """Rust field info (None if missing_in_rust)."""

    message: str = ""
    """Human-readable description of the difference."""


class StructDiff(BaseModel):
    """Represents comparison result for a single struct."""

    struct_name: str
    """Name of the struct being compared."""

    go_struct: StructInfo | None = None
    """Go struct info (None if only in Rust)."""

    rust_struct: StructInfo | None = None
    """Rust struct info (None if only in Go)."""

    field_diffs: list[FieldDiff] = Field(default_factory=list)
    """List of field differences."""

    @property
    def has_differences(self) -> bool:
        """Check if there are any differences."""
        return any(d.status != "match" for d in self.field_diffs)


class CompareResult(BaseModel):
    """Overall comparison result between Go and Rust sources."""

    go_source: str
    """Go source file path."""

    rust_source: str
    """Rust source file path."""

    struct_diffs: list[StructDiff] = Field(default_factory=list)
    """List of struct comparison results."""

    missing_structs: list[str] = Field(default_factory=list)
    """Structs in Go but not in Rust."""

    extra_structs: list[str] = Field(default_factory=list)
    """Structs in Rust but not in Go."""
