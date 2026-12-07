"""API Test Generator - Generates test code and API clients (FLAW #13)"""

from typing import Dict, List, Optional, Any
from textwrap import indent

from prism.api_scanner import DiscoveredAPIEndpoint, APIScanResult
from prism.api_extractor import APIConventions

from .models import (
    GeneratedCode,
    TargetLanguage,
    CodeGenerationType,
    APIClientSpec,
    TestCaseSpec,
    ModelSpec,
    ModelFieldSpec,
    CodeGenerationConfig,
    GenerationResult,
)


class PythonCodeGenerator:
    """Generate Python code for API client, models, and tests"""

    def __init__(self, config: CodeGenerationConfig):
        self.config = config

    def generate_client(self, endpoints: List[DiscoveredAPIEndpoint]) -> GeneratedCode:
        """Generate Python API client class"""
        code_lines = [
            "\"\"\"Auto-generated API client\"\"\"",
            "import requests",
            "from typing import Optional, Dict, Any",
            "from abc import ABC, abstractmethod",
            "",
            "",
        ]

        # Base class
        code_lines.extend([
            "class BaseAPIClient(ABC):",
            '    """Base class for API clients"""',
            "    def __init__(self, base_url: str = ''):",
            "        self.base_url = base_url",
            "        self.session = requests.Session()",
            "",
            "    def get(self, path: str, **kwargs) -> Dict[str, Any]:",
            "        response = self.session.get(f'{self.base_url}{path}', **kwargs)",
            "        return response.json()",
            "",
            "    def post(self, path: str, data: Optional[Dict] = None, **kwargs) -> Dict[str, Any]:",
            "        response = self.session.post(f'{self.base_url}{path}', json=data, **kwargs)",
            "        return response.json()",
            "",
            "    def put(self, path: str, data: Optional[Dict] = None, **kwargs) -> Dict[str, Any]:",
            "        response = self.session.put(f'{self.base_url}{path}', json=data, **kwargs)",
            "        return response.json()",
            "",
            "    def delete(self, path: str, **kwargs) -> Dict[str, Any]:",
            "        response = self.session.delete(f'{self.base_url}{path}', **kwargs)",
            "        return response.json() if response.text else {}",
            "",
            "",
        ])

        # API client class
        code_lines.append("class APIClient(BaseAPIClient):")
        code_lines.append('    """Generated API client for endpoints"""')
        code_lines.append("")

        # Generate methods for each endpoint
        for endpoint in endpoints:
            method_code = self._generate_endpoint_method(endpoint)
            code_lines.extend(indent(method_code, "    ").split("\n"))
            code_lines.append("")

        return GeneratedCode(
            filename="api_client.py",
            language=TargetLanguage.PYTHON,
            content="\n".join(code_lines),
            type=CodeGenerationType.CLIENT,
            description="Auto-generated API client class",
        )

    def generate_models(self, endpoints: List[DiscoveredAPIEndpoint]) -> GeneratedCode:
        """Generate Python response models"""
        code_lines = [
            "\"\"\"Auto-generated API response models\"\"\"",
            "from dataclasses import dataclass",
            "from typing import Optional, List, Any",
            "",
            "",
        ]

        # Generate models from response bodies
        generated_models = set()

        for endpoint in endpoints:
            if endpoint.response_body and isinstance(endpoint.response_body, dict):
                model_name = self._path_to_model_name(endpoint.path)

                if model_name not in generated_models:
                    model_code = self._generate_model_class(model_name, endpoint.response_body)
                    code_lines.extend(model_code.split("\n"))
                    code_lines.append("")
                    generated_models.add(model_name)

        return GeneratedCode(
            filename="api_models.py",
            language=TargetLanguage.PYTHON,
            content="\n".join(code_lines),
            type=CodeGenerationType.MODELS,
            description="Auto-generated API response models",
        )

    def generate_tests(self, endpoints: List[DiscoveredAPIEndpoint]) -> GeneratedCode:
        """Generate Python test cases"""
        code_lines = [
            "\"\"\"Auto-generated API tests\"\"\"",
            "import pytest",
            "from api_client import APIClient",
            "from unittest.mock import Mock, patch",
            "",
            "",
            "class TestAPIClient:",
            '    """Test cases for API client"""',
            "    @pytest.fixture",
            "    def client(self):",
            "        return APIClient(base_url='https://api.example.com')",
            "",
        ]

        # Generate test methods
        for endpoint in endpoints:
            test_code = self._generate_test_method(endpoint)
            code_lines.extend(indent(test_code, "    ").split("\n"))
            code_lines.append("")

        return GeneratedCode(
            filename="test_api.py",
            language=TargetLanguage.PYTHON,
            content="\n".join(code_lines),
            type=CodeGenerationType.TESTS,
            description="Auto-generated API tests",
        )

    def _generate_endpoint_method(self, endpoint: DiscoveredAPIEndpoint) -> str:
        """Generate a single endpoint method"""
        method_name = self._path_to_method_name(endpoint.path)
        method_lower = endpoint.method.lower()

        code = f'def {method_name}(self'

        # Add parameters from path
        path_params = self._extract_path_params(endpoint.path)
        for param in path_params:
            code += f', {param}: str'

        code += ') -> Dict[str, Any]:'
        code += f'\n    """HTTP {endpoint.method} {endpoint.path}"""'
        code += f'\n    return self.{method_lower}("{endpoint.path}")'

        return code

    def _generate_test_method(self, endpoint: DiscoveredAPIEndpoint) -> str:
        """Generate a test method for an endpoint"""
        method_name = self._path_to_method_name(endpoint.path)
        test_name = f"test_{method_name}"

        code = f"def {test_name}(self, client, mocker):"
        code += f'\n    """Test {endpoint.method} {endpoint.path}"""'
        code += f'\n    mock_response = {{"data": "test_data"}}'
        code += f'\n    mocker.patch.object(client, "{endpoint.method.lower()}", return_value=mock_response)'
        code += f'\n    result = client.{method_name}()'
        code += f'\n    assert result == mock_response'

        return code

    def _generate_model_class(self, model_name: str, response_body: Dict) -> str:
        """Generate a dataclass model"""
        lines = [
            "@dataclass",
            f"class {model_name}:",
            f'    """Auto-generated model for {model_name}"""',
        ]

        for key, value in response_body.items():
            py_type = self._python_type_for_value(value)
            lines.append(f"    {key}: {py_type} = None")

        return "\n".join(lines)

    @staticmethod
    def _path_to_method_name(path: str) -> str:
        """Convert path to method name"""
        # Remove leading slash, replace special chars
        name = path.lstrip("/").replace("{", "").replace("}", "").replace("/", "_")
        # Remove duplicates underscores
        while "__" in name:
            name = name.replace("__", "_")
        return name.rstrip("_")

    @staticmethod
    def _path_to_model_name(path: str) -> str:
        """Convert path to model name"""
        name = PythonCodeGenerator._path_to_method_name(path)
        return "".join(word.capitalize() for word in name.split("_"))

    @staticmethod
    def _extract_path_params(path: str) -> List[str]:
        """Extract parameter names from path"""
        import re

        params = re.findall(r"\{(\w+)\}", path)
        return params

    @staticmethod
    def _python_type_for_value(value: Any) -> str:
        """Get Python type for value"""
        if isinstance(value, bool):
            return "bool"
        elif isinstance(value, int):
            return "int"
        elif isinstance(value, float):
            return "float"
        elif isinstance(value, str):
            return "str"
        elif isinstance(value, list):
            return "List[Any]"
        elif isinstance(value, dict):
            return "Dict[str, Any]"
        else:
            return "Any"


class TypeScriptCodeGenerator:
    """Generate TypeScript code for API client, models, and tests"""

    def __init__(self, config: CodeGenerationConfig):
        self.config = config

    def generate_client(self, endpoints: List[DiscoveredAPIEndpoint]) -> GeneratedCode:
        """Generate TypeScript API client"""
        code_lines = [
            "/**",
            " * Auto-generated API client",
            " */",
            "import axios, { AxiosInstance } from 'axios';",
            "",
            "interface RequestOptions {",
            "  headers?: Record<string, string>;",
            "  params?: Record<string, any>;",
            "}",
            "",
            "export class APIClient {",
            "  private client: AxiosInstance;",
            "",
            "  constructor(baseURL: string = '') {",
            "    this.client = axios.create({ baseURL });",
            "  }",
            "",
        ]

        # Generate methods
        for endpoint in endpoints:
            method_code = self._generate_endpoint_method(endpoint)
            code_lines.extend(method_code.split("\n"))
            code_lines.append("")

        code_lines.append("}")

        return GeneratedCode(
            filename="api_client.ts",
            language=TargetLanguage.TYPESCRIPT,
            content="\n".join(code_lines),
            type=CodeGenerationType.CLIENT,
            description="Auto-generated TypeScript API client",
        )

    def _generate_endpoint_method(self, endpoint: DiscoveredAPIEndpoint) -> str:
        """Generate endpoint method in TypeScript"""
        method_name = self._path_to_method_name(endpoint.path)
        method_lower = endpoint.method.lower()

        code = f"  async {method_name}(options?: RequestOptions): Promise<any> {{"
        code += f'\n    return this.client.{method_lower}("{endpoint.path}", options);'
        code += "\n  }"

        return code

    @staticmethod
    def _path_to_method_name(path: str) -> str:
        """Convert path to camelCase method name"""
        import re

        name = path.lstrip("/").replace("{", "").replace("}", "").replace("/", "_")
        while "__" in name:
            name = name.replace("__", "_")

        # Convert to camelCase
        parts = name.rstrip("_").split("_")
        return parts[0] + "".join(p.capitalize() for p in parts[1:])


class CodeGenerator:
    """Main code generator - orchestrates all language generators"""

    def __init__(self, config: CodeGenerationConfig):
        self.config = config
        self.generators = {
            TargetLanguage.PYTHON: PythonCodeGenerator(config),
            TargetLanguage.TYPESCRIPT: TypeScriptCodeGenerator(config),
        }

    def generate(self, endpoints: List[DiscoveredAPIEndpoint]) -> GenerationResult:
        """Generate code for all specified types"""
        result = GenerationResult(
            success=True,
            language=self.config.language,
        )

        try:
            generator = self.generators.get(self.config.language)
            if not generator:
                result.success = False
                result.errors.append(f"No generator for {self.config.language}")
                return result

            # Generate requested code types
            types_to_generate = (
                [CodeGenerationType.CLIENT, CodeGenerationType.MODELS, CodeGenerationType.TESTS]
                if CodeGenerationType.ALL in self.config.target_types
                else self.config.target_types
            )

            if CodeGenerationType.CLIENT in types_to_generate:
                result.generated_files.append(generator.generate_client(endpoints))

            if CodeGenerationType.MODELS in types_to_generate:
                result.generated_files.append(generator.generate_models(endpoints))

            if CodeGenerationType.TESTS in types_to_generate:
                result.generated_files.append(generator.generate_tests(endpoints))

            result.summary = {
                "total_endpoints": len(endpoints),
                "files_generated": len(result.generated_files),
                "language": self.config.language.value,
            }

        except Exception as e:
            result.success = False
            result.errors.append(str(e))

        return result
