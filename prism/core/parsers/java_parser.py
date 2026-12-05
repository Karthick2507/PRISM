"""Java parser."""
import re
from typing import List

from prism.core.parsers.base import AbstractParser, CodeElement


class JavaParser(AbstractParser):
    """Parse Java files using regex patterns."""

    language = "java"
    file_extensions = [".java"]

    def _extract_elements(self) -> List[CodeElement]:
        """Extract code elements from Java content."""
        elements = []

        # Extract imports
        elements.extend(self._extract_imports())

        # Extract classes
        elements.extend(self._extract_classes())

        # Extract methods
        elements.extend(self._extract_methods())

        # Extract constants
        elements.extend(self._extract_constants())

        return elements

    def _extract_imports(self) -> List[CodeElement]:
        """Extract import statements."""
        elements = []

        # Match: import package.Class; or import package.*;
        pattern = r'import\s+((?:[\w.]+\.)?[\w.*]+);'

        for match in re.finditer(pattern, self.content):
            line_num = self.content[:match.start()].count('\n') + 1
            package = match.group(1)
            signature = f"import {package};"

            elements.append(CodeElement(
                name=package.split('.')[-1],
                type="import",
                line_number=line_num,
                column=match.start(),
                file_path=self.file_path,
                language=self.language,
                signature=signature
            ))

        return elements

    def _extract_classes(self) -> List[CodeElement]:
        """Extract class declarations."""
        elements = []

        # Match: public class Name extends Base implements Interface
        pattern = r'(?:public\s+)?(?:abstract\s+)?class\s+(\w+)(?:\s+extends\s+(\w+))?(?:\s+implements\s+([^{]+))?'

        for match in re.finditer(pattern, self.content):
            line_num = self.content[:match.start()].count('\n') + 1
            name = match.group(1)
            base = match.group(2)
            interfaces = match.group(3)

            signature = f"class {name}"
            if base:
                signature += f" extends {base}"
            if interfaces:
                signature += f" implements {interfaces.strip()}"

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

    def _extract_methods(self) -> List[CodeElement]:
        """Extract method declarations."""
        elements = []

        # Match: visibility type name(params)
        # e.g., public String getName(String id)
        pattern = r'(?:public|private|protected)?\s+(?:static\s+)?(?:synchronized\s+)?(\w+)\s+(\w+)\s*\(([^)]*)\)(?:\s+throws\s+([^{]+))?'

        for match in re.finditer(pattern, self.content):
            line_num = self.content[:match.start()].count('\n') + 1
            return_type = match.group(1)
            name = match.group(2)
            params = match.group(3)
            throws = match.group(4)

            # Skip if likely not a method (constructors, etc.)
            if name in ['if', 'for', 'while', 'catch', 'switch']:
                continue

            signature = f"{return_type} {name}({params})"
            if throws:
                signature += f" throws {throws.strip()}"

            elements.append(CodeElement(
                name=name,
                type="method",
                line_number=line_num,
                column=match.start(),
                file_path=self.file_path,
                language=self.language,
                signature=signature,
                parameters=self._parse_parameters(params),
                return_type=return_type
            ))

        return elements

    def _extract_constants(self) -> List[CodeElement]:
        """Extract static final declarations."""
        elements = []

        # Match: public static final TYPE CONSTANT = value;
        pattern = r'(?:public|private)?\s+static\s+final\s+(\w+)\s+([A-Z_]+)\s*=\s*([^;]+);'

        for match in re.finditer(pattern, self.content):
            line_num = self.content[:match.start()].count('\n') + 1
            type_name = match.group(1)
            name = match.group(2)
            value = match.group(3).strip()

            signature = f"static final {type_name} {name} = {value}"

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
        """Parse method parameters."""
        if not params_str:
            return []

        params = []
        for p in params_str.split(','):
            # Remove type, keep only name
            parts = p.strip().split()
            if len(parts) >= 2:
                params.append(parts[-1])
            elif parts:
                params.append(parts[0])

        return params
