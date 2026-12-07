"""Data models for API Models Generator (FLAW #14)"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Union
from enum import Enum


class FieldType(Enum):
    """Python/TypeScript field types"""
    STRING = "str"
    INT = "int"
    FLOAT = "float"
    BOOL = "bool"
    LIST = "list"
    DICT = "dict"
    OPTIONAL = "optional"
    CUSTOM = "custom"
    ANY = "any"


class ValidationRule(Enum):
    """Data validation rules"""
    REQUIRED = "required"
    MIN_LENGTH = "min_length"
    MAX_LENGTH = "max_length"
    PATTERN = "pattern"
    MIN_VALUE = "min_value"
    MAX_VALUE = "max_value"
    ENUM = "enum"
    CUSTOM = "custom"


@dataclass
class FieldValidator:
    """Validation rule for a field"""
    rule: ValidationRule
    value: Any
    error_message: Optional[str] = None


@dataclass
class ModelField:
    """A field in a data model"""
    name: str
    type_name: str
    required: bool = False
    default_value: Optional[Any] = None
    description: str = ""
    validators: List[FieldValidator] = field(default_factory=list)
    nested_model: Optional['DataModel'] = None


@dataclass
class DataModel:
    """A data model (request/response)"""
    name: str
    fields: List[ModelField] = field(default_factory=list)
    base_classes: List[str] = field(default_factory=list)
    docstring: str = ""
    is_request: bool = False
    is_response: bool = False
    is_enum: bool = False
    enum_values: List[str] = field(default_factory=list)


@dataclass
class ModelGenerationSpec:
    """Specification for model generation"""
    request_models: List[DataModel] = field(default_factory=list)
    response_models: List[DataModel] = field(default_factory=list)
    shared_models: List[DataModel] = field(default_factory=list)
    enums: List[DataModel] = field(default_factory=list)


@dataclass
class GeneratedModel:
    """Generated model code"""
    model_name: str
    language: str
    content: str
    model_type: str  # "request", "response", "shared", "enum"
    dependencies: List[str] = field(default_factory=list)
    validation_code: Optional[str] = None


@dataclass
class ModelsGenerationResult:
    """Result of model generation"""
    success: bool
    language: str
    models: List[GeneratedModel] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    summary: Dict[str, Any] = field(default_factory=dict)
