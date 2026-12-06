"""Multi-language code parser for pattern extraction."""
import ast
import re
import logging
from typing import Dict, List, Optional, Any, Set
from pathlib import Path
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class ParsedElement:
    """Represents a parsed code element."""
    name: str
    type: str  # 'function', 'class', 'variable', 'import', etc.
    language: str
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ParsedFile:
    """Results from parsing a single file."""
    file_path: str
    language: str
    functions: List[ParsedElement] = field(default_factory=list)
    classes: List[ParsedElement] = field(default_factory=list)
    imports: List[ParsedElement] = field(default_factory=list)
    variables: List[ParsedElement] = field(default_factory=list)
    patterns: Dict[str, Any] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)


class CodeParser:
    """Parse code in multiple languages."""

    SUPPORTED_LANGUAGES = {
        ".py": "python",
        ".js": "javascript",
        ".jsx": "javascript",
        ".ts": "typescript",
        ".tsx": "typescript",
        ".java": "java",
        ".cs": "csharp",
    }

    # Convenience set of supported extensions
    SUPPORTED_EXTENSIONS = set(SUPPORTED_LANGUAGES.keys())

    @classmethod
    def parse_file(cls, file_path: str) -> ParsedFile:
        """Parse a code file and extract elements.

        Args:
            file_path: Path to the file

        Returns:
            ParsedFile with extracted elements
        """
        path = Path(file_path)
        ext = path.suffix.lower()

        if ext not in cls.SUPPORTED_LANGUAGES:
            return ParsedFile(file_path=file_path, language="unknown")

        language = cls.SUPPORTED_LANGUAGES[ext]

        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()

            if language == "python":
                return cls._parse_python(file_path, content)
            elif language in ["javascript", "typescript"]:
                return cls._parse_javascript(file_path, content, language)
            elif language == "java":
                return cls._parse_java(file_path, content)
            elif language == "csharp":
                return cls._parse_csharp(file_path, content)

        except Exception as e:
            logger.error(f"Error parsing {file_path}: {e}")
            return ParsedFile(file_path=file_path, language=language, errors=[str(e)])

        return ParsedFile(file_path=file_path, language=language)

    @classmethod
    def _parse_python(cls, file_path: str, content: str) -> ParsedFile:
        """Parse Python file using AST."""
        result = ParsedFile(file_path=file_path, language="python")

        try:
            tree = ast.parse(content)
        except SyntaxError as e:
            result.errors.append(f"Syntax error: {e}")
            return result

        naming_styles = set()

        for node in ast.walk(tree):
            try:
                if isinstance(node, ast.FunctionDef):
                    naming_styles.add(cls._detect_naming_style(node.name))
                    result.functions.append(
                        ParsedElement(
                            name=node.name,
                            type="function",
                            language="python",
                            metadata={
                                "async": isinstance(node, ast.AsyncFunctionDef),
                                "args": len(node.args.args),
                                "decorators": [d.id if hasattr(d, 'id') else str(d) for d in node.decorator_list],
                            }
                        )
                    )

                elif isinstance(node, ast.AsyncFunctionDef):
                    naming_styles.add(cls._detect_naming_style(node.name))
                    result.functions.append(
                        ParsedElement(
                            name=node.name,
                            type="async_function",
                            language="python",
                            metadata={"args": len(node.args.args)}
                        )
                    )

                elif isinstance(node, ast.ClassDef):
                    naming_styles.add(cls._detect_naming_style(node.name))
                    result.classes.append(
                        ParsedElement(
                            name=node.name,
                            type="class",
                            language="python",
                            metadata={
                                "bases": [b.id if hasattr(b, 'id') else str(b) for b in node.bases],
                                "methods": len([n for n in node.body if isinstance(n, ast.FunctionDef)]),
                            }
                        )
                    )

                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        result.imports.append(
                            ParsedElement(
                                name=alias.name,
                                type="import",
                                language="python",
                                metadata={"as": alias.asname}
                            )
                        )

                elif isinstance(node, ast.ImportFrom):
                    for alias in node.names:
                        result.imports.append(
                            ParsedElement(
                                name=alias.name,
                                type="from_import",
                                language="python",
                                metadata={"module": node.module}
                            )
                        )

            except Exception as e:
                logger.debug(f"Error processing node: {e}")

        result.patterns["naming_styles"] = list(naming_styles)
        return result

    @classmethod
    def _parse_javascript(cls, file_path: str, content: str, language: str) -> ParsedFile:
        """Parse JavaScript/TypeScript file using regex."""
        result = ParsedFile(file_path=file_path, language=language)

        naming_styles = set()

        # Extract functions
        func_pattern = r'(?:async\s+)?(?:function\s+)?(\w+)\s*(?:\<[^>]+\>)?\s*\(([^)]*)\)'
        for match in re.finditer(func_pattern, content):
            name = match.group(1)
            args = match.group(2)
            naming_styles.add(cls._detect_naming_style(name))
            result.functions.append(
                ParsedElement(
                    name=name,
                    type="function",
                    language=language,
                    metadata={
                        "async": "async" in content[max(0, match.start()-10):match.start()],
                        "args": len([a.strip() for a in args.split(',') if a.strip()])
                    }
                )
            )

        # Extract classes
        class_pattern = r'class\s+(\w+)(?:\s+extends\s+(\w+))?'
        for match in re.finditer(class_pattern, content):
            name = match.group(1)
            extends = match.group(2)
            naming_styles.add(cls._detect_naming_style(name))
            result.classes.append(
                ParsedElement(
                    name=name,
                    type="class",
                    language=language,
                    metadata={"extends": extends}
                )
            )

        # Extract imports
        import_pattern = r'(?:import|require)\s+(?:\{[^}]+\}|(?:\w+\s+as\s+)?[\w*]+)?(?:\s+from\s+)?[\'"]([^\'"]+)[\'"]'
        for match in re.finditer(import_pattern, content):
            module = match.group(1)
            result.imports.append(
                ParsedElement(
                    name=module,
                    type="import",
                    language=language
                )
            )

        # Extract variables (top-level)
        var_pattern = r'(?:const|let|var)\s+(\w+)\s*='
        for match in re.finditer(var_pattern, content):
            name = match.group(1)
            naming_styles.add(cls._detect_naming_style(name))
            result.variables.append(
                ParsedElement(
                    name=name,
                    type="variable",
                    language=language
                )
            )

        result.patterns["naming_styles"] = list(naming_styles)
        return result

    @classmethod
    def _parse_java(cls, file_path: str, content: str) -> ParsedFile:
        """Parse Java file using regex."""
        result = ParsedFile(file_path=file_path, language="java")

        naming_styles = set()

        # Extract class definition
        class_pattern = r'(?:public|private|protected)?\s*class\s+(\w+)(?:\s+extends\s+(\w+))?'
        for match in re.finditer(class_pattern, content):
            name = match.group(1)
            extends = match.group(2)
            naming_styles.add(cls._detect_naming_style(name))
            result.classes.append(
                ParsedElement(
                    name=name,
                    type="class",
                    language="java",
                    metadata={"extends": extends}
                )
            )

        # Extract methods
        method_pattern = r'(?:public|private|protected)?\s*(?:static)?\s*(?:\w+(?:<[^>]+>)?)\s+(\w+)\s*\(([^)]*)\)'
        for match in re.finditer(method_pattern, content):
            name = match.group(1)
            args = match.group(2)
            naming_styles.add(cls._detect_naming_style(name))
            result.functions.append(
                ParsedElement(
                    name=name,
                    type="method",
                    language="java",
                    metadata={"args": len([a.strip() for a in args.split(',') if a.strip()])}
                )
            )

        # Extract imports
        import_pattern = r'import\s+(?:static\s+)?([^;]+);'
        for match in re.finditer(import_pattern, content):
            module = match.group(1)
            result.imports.append(
                ParsedElement(
                    name=module,
                    type="import",
                    language="java"
                )
            )

        result.patterns["naming_styles"] = list(naming_styles)
        return result

    @classmethod
    def _parse_csharp(cls, file_path: str, content: str) -> ParsedFile:
        """Parse C# file using regex."""
        result = ParsedFile(file_path=file_path, language="csharp")

        naming_styles = set()

        # Extract namespace
        namespace_pattern = r'namespace\s+([^{]+)'
        namespace_match = re.search(namespace_pattern, content)
        if namespace_match:
            result.patterns["namespace"] = namespace_match.group(1).strip()

        # Extract classes
        class_pattern = r'(?:public|private|internal|protected)?\s*class\s+(\w+)(?:\s*:\s*([^{]+))?'
        for match in re.finditer(class_pattern, content):
            name = match.group(1)
            bases = match.group(2)
            naming_styles.add(cls._detect_naming_style(name))
            result.classes.append(
                ParsedElement(
                    name=name,
                    type="class",
                    language="csharp",
                    metadata={"bases": bases.strip() if bases else None}
                )
            )

        # Extract methods and properties
        method_pattern = r'(?:public|private|internal|protected)?\s*(?:static)?\s*(?:\w+(?:<[^>]+>)?)\s+(\w+)\s*(?:\(|{|\s*=>)'
        for match in re.finditer(method_pattern, content):
            name = match.group(1)
            # Simple heuristic: if followed by (, it's a method; if by { or =>, it's a property
            is_method = '(' in content[match.end():match.end()+10]
            naming_styles.add(cls._detect_naming_style(name))

            if is_method:
                result.functions.append(
                    ParsedElement(
                        name=name,
                        type="method",
                        language="csharp"
                    )
                )
            else:
                result.variables.append(
                    ParsedElement(
                        name=name,
                        type="property",
                        language="csharp"
                    )
                )

        # Extract usings
        using_pattern = r'using\s+([^;]+);'
        for match in re.finditer(using_pattern, content):
            module = match.group(1)
            result.imports.append(
                ParsedElement(
                    name=module,
                    type="using",
                    language="csharp"
                )
            )

        result.patterns["naming_styles"] = list(naming_styles)
        return result

    @staticmethod
    def _detect_naming_style(name: str) -> str:
        """Detect naming style of a string.

        Returns:
            One of: 'snake_case', 'camelCase', 'PascalCase', 'CONSTANT_CASE', 'kebab-case'
        """
        if not name:
            return "unknown"

        if name.isupper() and "_" in name:
            return "CONSTANT_CASE"
        elif "_" in name:
            return "snake_case"
        elif name[0].isupper():
            return "PascalCase"
        elif "-" in name:
            return "kebab-case"
        elif name[0].islower():
            return "camelCase"

        return "unknown"

    @classmethod
    def extract_imports(cls, parsed: ParsedFile) -> List[str]:
        """Get all imported modules."""
        return [imp.name for imp in parsed.imports]

    @classmethod
    def extract_functions(cls, parsed: ParsedFile) -> List[str]:
        """Get all function/method names."""
        return [func.name for func in parsed.functions]

    @classmethod
    def extract_classes(cls, parsed: ParsedFile) -> List[str]:
        """Get all class names."""
        return [cls_elem.name for cls_elem in parsed.classes]

    @classmethod
    def extract_patterns(cls, parsed: ParsedFile) -> Dict[str, Any]:
        """Extract all patterns from parsed file."""
        return {
            "functions": cls.extract_functions(parsed),
            "classes": cls.extract_classes(parsed),
            "imports": cls.extract_imports(parsed),
            "variables": [var.name for var in parsed.variables],
            "naming_styles": parsed.patterns.get("naming_styles", []),
            "file_language": parsed.language,
            "element_count": len(parsed.functions) + len(parsed.classes) + len(parsed.imports),
        }
