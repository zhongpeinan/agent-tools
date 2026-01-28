"""Parsers for Go and Rust struct definitions."""

from structlint.parsers.base import StructParser
from structlint.parsers.go import GoParser
from structlint.parsers.rust import RustParser

__all__ = ["StructParser", "GoParser", "RustParser"]
