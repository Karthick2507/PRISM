"""C# (.NET) parser."""
import re
from typing import List

from prism.core.parsers.base import AbstractParser, CodeElement


class CSharpParser(AbstractParser):
    """Parse C# files using regex patterns."""

    language = "csharp"
    file_extensions = [".cs"]

    def _extract_elements(self) -> List[CodeElement]:
        """Extract code elements from C# content."""
        elements = []

        # Extract namespaces
        elements.extend(self._extract_namespaces())

        # Extract usings
        elements.extend(self._extract_usings())

        # Extract classes
        elements.extend(self._extract_classes())

        # Extract interfaces
        elements.extend(self._extract_interfaces())

        # Extract methods
        elements.extend(self._extract_methods())

        # Extract properties
        elements.extend(self._extract_properties())

        # Extract constants
        elements.extend(self._extract_constants())

        return elements

    def _extract_namespaces(self) -> List[CodeElement]:
        """Extract namespace declarations."""
        elements = []

        # Match: namespace Name or namespace Name.Sub
        pattern = r'namespace\s+([\w.]+)\s*[{;]'

        for match in re.finditer(pattern, self.content):
            line_num = self.content[:match.start()].count('\n') + 1
            name = match.group(1)
            signature = f"namespace {name}"

            elements.append(CodeElement(
                name=name,
                type="namespace",
                line_number=line_num,
                column=match.start(),
                file_path=self.file_path,
                language=self.language,
                signature=signature
            ))

        return elements

    def _extract_usings(self) -> List[CodeElement]:
        """Extract using statements."""
        elements = []

        # Match: using Name; or using Alias = Name;
        pattern = r'using\s+([\w.]+)(?:\s*=\s*([\w.]+))?\s*;'

        for match in re.finditer(pattern, self.content):
            line_num = self.content[:match.start()].count('\n') + 1
            alias = match.group(1)
            namespace = match.group(2) or match.group(1)
            signature = f"using {alias}"
            if match.group(2):
                signature = f"using {alias} = {namespace}"

            elements.append(CodeElement(
                name=alias,
                type="using",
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

        # Match: [attributes] public class Name : BaseClass
        pattern = r'(?:public|private|internal|protected)?\s+(?:abstract\s+)?(?:sealed\s+)?class\s+(\w+)(?:\s*:\s*([^\{]+))?'

        for match in re.finditer(pattern, self.content):
            line_num = self.content[:match.start()].count('\n') + 1
            name = match.group(1)
            base = match.group(2)

            signature = f"class {name}"
            if base:
                signature += f" : {base.strip()}"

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

        # Match: interface Name : BaseInterface
        pattern = r'(?:public|private|internal)?\s+interface\s+(\w+)(?:\s*:\s*([^\{]+))?'

        for match in re.finditer(pattern, self.content):
            line_num = self.content[:match.start()].count('\n') + 1
            name = match.group(1)
            base = match.group(2)

            signature = f"interface {name}"
            if base:
                signature += f" : {base.strip()}"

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

    def _extract_methods(self) -> List[CodeElement]:
        """Extract method declarations."""
        elements = []

        # Match: visibility type name(params) or async Task name(params)
        # e.g., public string GetName(string id) or public async Task LoginAsync(string user)
        pattern = r'(?:public|private|protected|internal)?\s+(?:async\s+)?(?:static\s+)?(?:virtual\s+)?(?:override\s+)?(\w+)\s+(\w+)\s*\(([^)]*)\)(?:\s*:\s*\w+)?'

        for match in re.finditer(pattern, self.content):
            line_num = self.content[:match.start()].count('\n') + 1
            return_type = match.group(1)
            name = match.group(2)
            params = match.group(3)

            # Skip keywords that look like methods
            if name in ['if', 'for', 'while', 'catch', 'switch', 'using', 'lock']:
                continue

            signature = f"{return_type} {name}({params})"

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

    def _extract_properties(self) -> List[CodeElement]:
        """Extract property declarations."""
        elements = []

        # Match: public Type PropertyName { get; set; }
        pattern = r'(?:public|private|protected|internal)?\s+(?:virtual\s+)?(?:override\s+)?(\w+)\s+(\w+)\s*\{\s*(?:get|set)'

        for match in re.finditer(pattern, self.content):
            line_num = self.content[:match.start()].count('\n') + 1
            type_name = match.group(1)
            name = match.group(2)

            # Skip if starts with lowercase (likely not a property)
            if name and name[0].islower():
                continue

            signature = f"{type_name} {name} {{ get; set; }}"

            elements.append(CodeElement(
                name=name,
                type="property",
                line_number=line_num,
                column=match.start(),
                file_path=self.file_path,
                language=self.language,
                signature=signature,
                return_type=type_name
            ))

        return elements

    def _extract_constants(self) -> List[CodeElement]:
        """Extract constant declarations."""
        elements = []

        # Match: public const type NAME = value;
        pattern = r'(?:public|private)?\s+const\s+(\w+)\s+([A-Z_]+)\s*=\s*([^;]+);'

        for match in re.finditer(pattern, self.content):
            line_num = self.content[:match.start()].count('\n') + 1
            type_name = match.group(1)
            name = match.group(2)
            value = match.group(3).strip()

            signature = f"const {type_name} {name} = {value}"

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
            # Handle: type name, type name = default, out type name, ref type name
            p = p.strip()
            # Remove modifiers like out, ref, in, params
            p = re.sub(r'^\s*(out|ref|in|params)\s+', '', p)
            # Remove default values
            p = re.sub(r'\s*=\s*.*$', '', p)
            # Get last token (parameter name)
            parts = p.split()
            if parts:
                params.append(parts[-1])

        return params
