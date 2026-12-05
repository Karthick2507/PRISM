"""TypeScript/JavaScript parser using Tree-sitter."""
import re
from typing import List

from prism.core.parsers.base import AbstractParser, CodeElement


class TypeScriptParser(AbstractParser):
    """Parse TypeScript files using regex patterns (fallback when Tree-sitter unavailable)."""

    language = "typescript"
    file_extensions = [".ts", ".tsx"]

    def _extract_elements(self) -> List[CodeElement]:
        """Extract code elements from TypeScript content."""
        elements = []

        # Extract imports
        elements.extend(self._extract_imports())

        # Extract functions
        elements.extend(self._extract_functions())

        # Extract classes
        elements.extend(self._extract_classes())

        # Extract interfaces
        elements.extend(self._extract_interfaces())

        # Extract constants
        elements.extend(self._extract_constants())

        return elements

    def _extract_imports(self) -> List[CodeElement]:
        """Extract import statements."""
        elements = []

        # Match: import x from 'module' or import { x } from 'module'
        pattern = r'import\s+(?:{[^}]+}|[\w\s,]+)\s+from\s+["\']([^"\']+)["\']'

        for match in re.finditer(pattern, self.content):
            line_num = self.content[:match.start()].count('\n') + 1
            signature = match.group(0)

            elements.append(CodeElement(
                name=signature.split()[-3],  # Get first import name
                type="import",
                line_number=line_num,
                column=match.start(),
                file_path=self.file_path,
                language=self.language,
                signature=signature
            ))

        return elements

    def _extract_functions(self) -> List[CodeElement]:
        """Extract function declarations."""
        elements = []

        # Match: function name(args) or const name = (args) =>
        patterns = [
            r'(?:export\s+)?(?:async\s+)?function\s+(\w+)\s*\(([^)]*)\)',
            r'(?:export\s+)?(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?\(([^)]*)\)\s*=>',
        ]

        for pattern in patterns:
            for match in re.finditer(pattern, self.content):
                line_num = self.content[:match.start()].count('\n') + 1
                name = match.group(1)
                params = match.group(2)
                signature = f"function {name}({params})"

                elements.append(CodeElement(
                    name=name,
                    type="function",
                    line_number=line_num,
                    column=match.start(),
                    file_path=self.file_path,
                    language=self.language,
                    signature=signature,
                    parameters=self._parse_parameters(params)
                ))

        return elements

    def _extract_classes(self) -> List[CodeElement]:
        """Extract class declarations."""
        elements = []

        # Match: class Name extends Base
        pattern = r'(?:export\s+)?class\s+(\w+)(?:\s+extends\s+(\w+))?'

        for match in re.finditer(pattern, self.content):
            line_num = self.content[:match.start()].count('\n') + 1
            name = match.group(1)
            base = match.group(2)
            signature = f"class {name}"
            if base:
                signature += f" extends {base}"

            elements.append(CodeElement(
                name=name,
                type="class",
                line_number=line_num,
                column=match.start(),
                file_path=self.file_path,
                language=self.language,
                signature=signature
            ))

        return elements

    def _extract_interfaces(self) -> List[CodeElement]:
        """Extract interface declarations."""
        elements = []

        # Match: interface Name extends Base
        pattern = r'(?:export\s+)?interface\s+(\w+)(?:\s+extends\s+([^{]+))?'

        for match in re.finditer(pattern, self.content):
            line_num = self.content[:match.start()].count('\n') + 1
            name = match.group(1)
            extends = match.group(2)
            signature = f"interface {name}"
            if extends:
                signature += f" extends {extends.strip()}"

            elements.append(CodeElement(
                name=name,
                type="interface",
                line_number=line_num,
                column=match.start(),
                file_path=self.file_path,
                language=self.language,
                signature=signature
            ))

        return elements

    def _extract_constants(self) -> List[CodeElement]:
        """Extract const declarations."""
        elements = []

        # Match: const NAME = value (all caps)
        pattern = r'(?:export\s+)?const\s+([A-Z_]+)\s*=\s*([^;]+);'

        for match in re.finditer(pattern, self.content):
            line_num = self.content[:match.start()].count('\n') + 1
            name = match.group(1)
            value = match.group(2).strip()
            signature = f"const {name} = {value}"

            elements.append(CodeElement(
                name=name,
                type="constant",
                line_number=line_num,
                column=match.start(),
                file_path=self.file_path,
                language=self.language,
                signature=signature
            ))

        return elements

    def _parse_parameters(self, params_str: str) -> List[str]:
        """Parse function parameters."""
        if not params_str:
            return []
        return [p.strip().split(':')[0] for p in params_str.split(',')]
