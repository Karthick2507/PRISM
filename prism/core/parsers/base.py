"""Abstract base parser for language-specific AST parsing."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class CodeElement:
    """Represents extracted code element."""
    name: str
    type: str  # function, class, variable, import, decorator, etc.
    line_number: int
    column: int
    file_path: str
    language: str
    signature: str  # Function/method signature
    docstring: Optional[str] = None
    decorators: List[str] = None
    parameters: List[str] = None
    return_type: Optional[str] = None
    body: Optional[str] = None

    def __post_init__(self):
        if self.decorators is None:
            self.decorators = []
        if self.parameters is None:
            self.parameters = []


class AbstractParser(ABC):
    """Abstract parser for different programming languages."""

    language: str = ""
    file_extensions: List[str] = []

    def __init__(self, file_path: str):
        self.file_path = file_path
        self.content = None

    def parse(self) -> List[CodeElement]:
        """Parse file and extract code elements."""
        self._load_content()
        return self._extract_elements()

    def _load_content(self):
        """Load file content."""
        with open(self.file_path, 'r', encoding='utf-8', errors='ignore') as f:
            self.content = f.read()

    @abstractmethod
    def _extract_elements(self) -> List[CodeElement]:
        """Extract code elements from content. Implement in subclasses."""
        pass

    def extract_functions(self) -> List[CodeElement]:
        """Extract all functions/methods."""
        return [el for el in self.parse() if el.type in ["function", "method"]]

    def extract_classes(self) -> List[CodeElement]:
        """Extract all classes."""
        return [el for el in self.parse() if el.type == "class"]

    def extract_imports(self) -> List[CodeElement]:
        """Extract all imports."""
        return [el for el in self.parse() if el.type == "import"]

    def extract_variables(self) -> List[CodeElement]:
        """Extract all variables/constants."""
        return [el for el in self.parse() if el.type in ["variable", "constant"]]

    def extract_decorators(self) -> List[CodeElement]:
        """Extract all decorators/annotations."""
        return [el for el in self.parse() if el.type in ["decorator", "annotation"]]
