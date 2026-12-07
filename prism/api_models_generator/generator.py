"""API Models Generator - Generates type-safe models (FLAW #14)"""

import json
from typing import Dict, List, Optional, Any, Set
from textwrap import indent

from prism.api_scanner import DiscoveredAPIEndpoint
from prism.api_extractor import APIConventions

from .models import (
    DataModel,
    ModelField,
    FieldType,
    GeneratedModel,
    ModelsGenerationResult,
    FieldValidator,
    ValidationRule,
)


class ModelAnalyzer:
    """Analyze API data to generate models"""

    @staticmethod
    def extract_models_from_endpoints(
        endpoints: List[DiscoveredAPIEndpoint],
    ) -> Dict[str, DataModel]:
        """Extract data models from API endpoints"""
        models = {}

        for endpoint in endpoints:
            # Extract request model
            if endpoint.request_body:
                request_model_name = ModelAnalyzer._get_model_name(
                    endpoint.path, "Request"
                )
                if request_model_name not in models:
                    model = ModelAnalyzer._create_model_from_dict(
                        request_model_name, endpoint.request_body, is_request=True
                    )
                    models[request_model_name] = model

            # Extract response model
            if endpoint.response_body:
                response_model_name = ModelAnalyzer._get_model_name(
                    endpoint.path, "Response"
                )
                if response_model_name not in models:
                    model = ModelAnalyzer._create_model_from_dict(
                        response_model_name, endpoint.response_body, is_response=True
                    )
                    models[response_model_name] = model

        return models

    @staticmethod
    def _get_model_name(path: str, suffix: str) -> str:
        """Generate model name from path"""
        name = path.lstrip("/").replace("{", "").replace("}", "").replace("/", "_")
        while "__" in name:
            name = name.replace("__", "_")
        name = name.rstrip("_")

        # Convert to PascalCase
        parts = name.split("_")
        pascal_name = "".join(word.capitalize() for word in parts if word)

        return pascal_name + suffix

    @staticmethod
    def _create_model_from_dict(
        model_name: str, data: Dict, is_request: bool = False, is_response: bool = False
    ) -> DataModel:
        """Create a model from a dictionary"""
        model = DataModel(
            name=model_name,
            is_request=is_request,
            is_response=is_response,
        )

        for key, value in data.items():
            field_type = ModelAnalyzer._infer_type(value)
            required = not isinstance(value, type(None))

            field = ModelField(
                name=key,
                type_name=field_type,
                required=required,
                description=f"Field {key}",
            )

            model.fields.append(field)

        return model

    @staticmethod
    def _infer_type(value: Any) -> str:
        """Infer Python type from value"""
        if isinstance(value, bool):
            return "bool"
        elif isinstance(value, int):
            return "int"
        elif isinstance(value, float):
            return "float"
        elif isinstance(value, str):
            return "str"
        elif isinstance(value, list):
            if value and isinstance(value[0], dict):
                return "List[Dict[str, Any]]"
            return "List[Any]"
        elif isinstance(value, dict):
            return "Dict[str, Any]"
        else:
            return "Any"


class PythonModelGenerator:
    """Generate Python models"""

    @staticmethod
    def generate_dataclass_model(model: DataModel) -> GeneratedModel:
        """Generate Python dataclass model"""
        code_lines = [
            "@dataclass",
            f"class {model.name}:",
            f'    """{model.docstring or model.name}"""',
        ]

        for field in model.fields:
            # Type annotation with optional
            type_str = field.type_name
            if not field.required:
                type_str = f"Optional[{type_str}]"

            # Field declaration
            if field.default_value is not None:
                field_line = (
                    f"    {field.name}: {type_str} = {field.default_value}"
                )
            elif not field.required:
                field_line = f"    {field.name}: {type_str} = None"
            else:
                field_line = f"    {field.name}: {type_str}"

            code_lines.append(field_line)

        # Add imports
        imports = ["from dataclasses import dataclass", "from typing import Optional, List, Dict, Any"]

        full_code = "\n".join(imports) + "\n\n" + "\n".join(code_lines)

        return GeneratedModel(
            model_name=model.name,
            language="python",
            content=full_code,
            model_type="response" if model.is_response else "request",
            dependencies=imports,
        )

    @staticmethod
    def generate_pydantic_model(model: DataModel) -> GeneratedModel:
        """Generate Pydantic model with validation"""
        code_lines = [
            f"class {model.name}(BaseModel):",
            f'    """{model.docstring or model.name}"""',
        ]

        for field in model.fields:
            type_str = field.type_name
            if not field.required:
                type_str = f"Optional[{type_str}]"

            # Add validators if any
            validators_str = ""
            if field.validators:
                validators_str = " = Field(..., "
                constraints = []
                for validator in field.validators:
                    if validator.rule == ValidationRule.MIN_LENGTH:
                        constraints.append(f"min_length={validator.value}")
                    elif validator.rule == ValidationRule.MAX_LENGTH:
                        constraints.append(f"max_length={validator.value}")
                    elif validator.rule == ValidationRule.PATTERN:
                        constraints.append(f"regex={validator.value}")

                if constraints:
                    validators_str += ", ".join(constraints) + ")"
                else:
                    validators_str = ""

            if validators_str:
                field_line = f"    {field.name}: {type_str}{validators_str}"
            elif not field.required:
                field_line = f"    {field.name}: {type_str} = None"
            else:
                field_line = f"    {field.name}: {type_str}"

            code_lines.append(field_line)

        # Add imports
        imports = [
            "from pydantic import BaseModel, Field",
            "from typing import Optional, List, Dict, Any",
        ]

        full_code = "\n".join(imports) + "\n\n" + "\n".join(code_lines)

        return GeneratedModel(
            model_name=model.name,
            language="python",
            content=full_code,
            model_type="response" if model.is_response else "request",
            dependencies=imports,
        )


class TypeScriptModelGenerator:
    """Generate TypeScript models"""

    @staticmethod
    def generate_interface_model(model: DataModel) -> GeneratedModel:
        """Generate TypeScript interface model"""
        code_lines = [
            f"/**",
            f" * {model.docstring or model.name}",
            f" */",
            f"export interface {model.name} {{",
        ]

        for field in model.fields:
            type_str = field.type_name
            if not field.required:
                type_str += " | null"

            optional_str = "?" if not field.required else ""
            field_line = f"  {field.name}{optional_str}: {type_str};"
            code_lines.append(field_line)

        code_lines.append("}")

        full_code = "\n".join(code_lines)

        return GeneratedModel(
            model_name=model.name,
            language="typescript",
            content=full_code,
            model_type="response" if model.is_response else "request",
        )

    @staticmethod
    def generate_class_model(model: DataModel) -> GeneratedModel:
        """Generate TypeScript class model"""
        code_lines = [
            f"/**",
            f" * {model.docstring or model.name}",
            f" */",
            f"export class {model.name} {{",
        ]

        # Constructor
        code_lines.append("  constructor(")
        for i, field in enumerate(model.fields):
            type_str = field.type_name
            if not field.required:
                type_str += " | null"
            optional_str = "?" if not field.required else ""
            comma = "," if i < len(model.fields) - 1 else ""
            code_lines.append(f"    public {field.name}{optional_str}: {type_str}{comma}")

        code_lines.append("  ) {}")
        code_lines.append("}")

        full_code = "\n".join(code_lines)

        return GeneratedModel(
            model_name=model.name,
            language="typescript",
            content=full_code,
            model_type="response" if model.is_response else "request",
        )


class ModelsGenerator:
    """Main models generator"""

    def __init__(self, language: str = "python", use_pydantic: bool = True):
        self.language = language
        self.use_pydantic = use_pydantic
        self.analyzer = ModelAnalyzer()

    def generate(
        self, endpoints: List[DiscoveredAPIEndpoint]
    ) -> ModelsGenerationResult:
        """Generate models from endpoints"""
        result = ModelsGenerationResult(
            success=True,
            language=self.language,
        )

        try:
            # Extract models from endpoints
            models = self.analyzer.extract_models_from_endpoints(endpoints)

            if self.language == "python":
                generator = PythonModelGenerator()
                for model_name, model in models.items():
                    if self.use_pydantic:
                        generated = generator.generate_pydantic_model(model)
                    else:
                        generated = generator.generate_dataclass_model(model)
                    result.models.append(generated)

            elif self.language == "typescript":
                generator = TypeScriptModelGenerator()
                for model_name, model in models.items():
                    generated = generator.generate_interface_model(model)
                    result.models.append(generated)

            result.summary = {
                "total_models": len(result.models),
                "request_models": len([m for m in models.values() if m.is_request]),
                "response_models": len([m for m in models.values() if m.is_response]),
                "language": self.language,
            }

        except Exception as e:
            result.success = False
            result.errors.append(str(e))

        return result
