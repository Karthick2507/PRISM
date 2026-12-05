"""Parser factory for selecting language-specific parsers."""
from pathlib import Path
from typing import Optional

from prism.core.parsers.base import AbstractParser
from prism.core.parsers.python_parser import PythonParser
from prism.core.parsers.typescript_parser import TypeScriptParser
from prism.core.parsers.javascript_parser import JavaScriptParser
from prism.core.parsers.java_parser import JavaParser
from prism.core.parsers.csharp_parser import CSharpParser


class ParserFactory:
    """Factory for creating language-specific parsers."""

    _PARSERS = {
        ".py": PythonParser,
        ".ts": TypeScriptParser,
        ".tsx": TypeScriptParser,
        ".js": JavaScriptParser,
        ".jsx": JavaScriptParser,
        ".java": JavaParser,
        ".cs": CSharpParser,
    }

    @classmethod
    def get_parser(cls, file_path: str) -> Optional[AbstractParser]:
        """Get parser for given file."""
        path = Path(file_path)
        ext = path.suffix.lower()

        parser_class = cls._PARSERS.get(ext)
        if parser_class:
            return parser_class(file_path)

        return None

    @classmethod
    def supports_language(cls, file_path: str) -> bool:
        """Check if file format is supported."""
        path = Path(file_path)
        return path.suffix.lower() in cls._PARSERS

    @classmethod
    def supported_extensions(cls) -> list:
        """Get list of supported file extensions."""
        return list(cls._PARSERS.keys())
