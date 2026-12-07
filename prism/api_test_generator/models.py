"""Data models for API Test Generator (FLAW #13)"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from enum import Enum


class TargetLanguage(Enum):
    """Target programming languages"""
    PYTHON = "python"
    TYPESCRIPT = "typescript"
    JAVA = "java"
    CSHARP = "csharp"


class CodeGenerationType(Enum):
    """Types of code to generate"""
    CLIENT = "client"
    MODELS = "models"
    TESTS = "tests"
    ALL = "all"


@dataclass
class GeneratedCode:
    """Represents generated code file"""
    filename: str
    language: TargetLanguage
    content: str
    type: CodeGenerationType
    description: str = ""
    dependencies: List[str] = field(default_factory=list)


@dataclass
class APIClientSpec:
    """Specification for API client generation"""
    class_name: str = "APIClient"
    base_class: str = "BaseAPIClient"
    imports: List[str] = field(default_factory=list)
    methods: List[Dict[str, Any]] = field(default_factory=list)
    docstring: str = ""


@dataclass
class TestCaseSpec:
    """Specification for a test case"""
    name: str
    endpoint_method: str
    endpoint_path: str
    http_method: str
    setup_code: str = ""
    request_data: Dict[str, Any] = field(default_factory=dict)
    expected_status: int = 200
    assertions: List[str] = field(default_factory=list)
    cleanup_code: str = ""


@dataclass
class ModelFieldSpec:
    """Specification for a model field"""
    name: str
    type_name: str
    required: bool = False
    default_value: Optional[Any] = None
    description: str = ""


@dataclass
class ModelSpec:
    """Specification for a data model"""
    name: str
    fields: List[ModelFieldSpec] = field(default_factory=list)
    base_class: str = ""
    docstring: str = ""
    imports: List[str] = field(default_factory=list)


@dataclass
class CodeGenerationConfig:
    """Configuration for code generation"""
    language: TargetLanguage = TargetLanguage.PYTHON
    target_types: List[CodeGenerationType] = field(default_factory=lambda: [CodeGenerationType.ALL])

    # Code style options
    use_type_hints: bool = True
    use_docstrings: bool = True
    use_dataclasses: bool = True

    # Generation options
    generate_mocks: bool = True
    generate_fixtures: bool = True
    include_error_cases: bool = True
    include_edge_cases: bool = True

    # Output options
    output_dir: str = "generated"
    package_name: str = "api"

    # Additional metadata
    author: str = "PRISM"
    version: str = "1.0.0"


@dataclass
class GenerationResult:
    """Result of code generation"""
    success: bool
    language: TargetLanguage
    generated_files: List[GeneratedCode] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    summary: Dict[str, Any] = field(default_factory=dict)
