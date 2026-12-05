"""Python AST-based parser."""
import ast
import inspect
from typing import List

from prism.core.parsers.base import AbstractParser, CodeElement


class PythonParser(AbstractParser):
    """Parse Python files using AST."""

    language = "python"
    file_extensions = [".py"]

    def _extract_elements(self) -> List[CodeElement]:
        """Extract code elements from Python AST."""
        elements = []

        try:
            tree = ast.parse(self.content)
        except SyntaxError as e:
            # Return empty list on syntax errors
            return elements

        # Extract top-level elements
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                elements.append(self._extract_function(node))
            elif isinstance(node, ast.AsyncFunctionDef):
                elements.append(self._extract_function(node, is_async=True))
            elif isinstance(node, ast.ClassDef):
                elements.append(self._extract_class(node))
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                elements.extend(self._extract_imports(node))
            elif isinstance(node, ast.Assign):
                elements.extend(self._extract_variables(node))

        return elements

    def _extract_function(self, node: ast.FunctionDef, is_async: bool = False) -> CodeElement:
        """Extract function/method information."""
        # Build signature
        sig_prefix = "async " if is_async else ""
        args = [arg.arg for arg in node.args.args]
        signature = f"{sig_prefix}def {node.name}({', '.join(args)})"

        # Extract decorators
        decorators = [ast.unparse(dec) for dec in node.decorator_list]

        # Get docstring
        docstring = ast.get_docstring(node)

        # Get return type annotation if present
        return_type = None
        if node.returns:
            return_type = ast.unparse(node.returns)

        return CodeElement(
            name=node.name,
            type="function",
            line_number=node.lineno,
            column=node.col_offset,
            file_path=self.file_path,
            language=self.language,
            signature=signature,
            docstring=docstring,
            decorators=decorators,
            parameters=args,
            return_type=return_type,
            body=ast.unparse(node)
        )

    def _extract_class(self, node: ast.ClassDef) -> CodeElement:
        """Extract class information."""
        # Build signature with base classes
        bases = [ast.unparse(base) for base in node.bases]
        bases_str = f"({', '.join(bases)})" if bases else ""
        signature = f"class {node.name}{bases_str}"

        # Extract decorators
        decorators = [ast.unparse(dec) for dec in node.decorator_list]

        # Get docstring
        docstring = ast.get_docstring(node)

        return CodeElement(
            name=node.name,
            type="class",
            line_number=node.lineno,
            column=node.col_offset,
            file_path=self.file_path,
            language=self.language,
            signature=signature,
            docstring=docstring,
            decorators=decorators,
            body=ast.unparse(node)
        )

    def _extract_imports(self, node) -> List[CodeElement]:
        """Extract import statements."""
        elements = []

        if isinstance(node, ast.Import):
            for alias in node.names:
                name = alias.asname if alias.asname else alias.name
                signature = f"import {alias.name}"
                if alias.asname:
                    signature += f" as {alias.asname}"

                elements.append(CodeElement(
                    name=name,
                    type="import",
                    line_number=node.lineno,
                    column=node.col_offset,
                    file_path=self.file_path,
                    language=self.language,
                    signature=signature
                ))

        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            for alias in node.names:
                name = alias.asname if alias.asname else alias.name
                signature = f"from {module} import {alias.name}"
                if alias.asname:
                    signature += f" as {alias.asname}"

                elements.append(CodeElement(
                    name=name,
                    type="import",
                    line_number=node.lineno,
                    column=node.col_offset,
                    file_path=self.file_path,
                    language=self.language,
                    signature=signature
                ))

        return elements

    def _extract_variables(self, node: ast.Assign) -> List[CodeElement]:
        """Extract variable assignments."""
        elements = []

        # Only extract module-level constants (all caps names)
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id.isupper():
                value = ast.unparse(node.value) if node.value else ""
                signature = f"{target.id} = {value}"

                elements.append(CodeElement(
                    name=target.id,
                    type="constant",
                    line_number=node.lineno,
                    column=node.col_offset,
                    file_path=self.file_path,
                    language=self.language,
                    signature=signature
                ))

        return elements
