"""Base parser protocol/interface."""

from typing import Protocol

from structlint.models import StructInfo


class StructParser(Protocol):
    """Protocol for struct parsers."""

    def parse_file(self, file_path: str) -> list[StructInfo]:
        """Parse a source file and return all struct definitions.

        Args:
            file_path: Path to the source file.

        Returns:
            List of StructInfo objects representing each struct found.
        """
        ...

    def parse_code(
        self, code: str, file_path: str = "<string>"
    ) -> list[StructInfo]:
        """Parse source code string and return all struct definitions.

        Args:
            code: Source code string.
            file_path: Optional file path for error messages.

        Returns:
            List of StructInfo objects representing each struct found.
        """
        ...
